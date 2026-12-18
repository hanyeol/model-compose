from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Tuple, Dict, List, Any, Union
from mindor.dsl.schema.component import MusicRendererComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import MusicRendererActionConfig, SfizzMusicRendererActionConfig
from mindor.dsl.schema.component.impl.music_renderer.impl.sfizz import SfizzMusicRendererInstrumentConfig
from mindor.core.foundation.streaming.audio import PcmStreamResource
from mindor.core.foundation.streaming.resources import StreamResource, save_stream_to_temporary_file
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.foundation.streaming.resolver import resolve_stream_resource
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.audio import encode_waveform_to_pcm
from ..base import MusicRendererDriver, MusicRendererDriverType, register_music_renderer_driver
from ..base import ComponentActionContext
from .common import MusicRendererAction
import asyncio, os

if TYPE_CHECKING:
    import numpy as np

# sfizz renders in fixed-size blocks; event timing is sample-accurate within a
# block via the per-event ``delay`` argument. 1024 matches pysfizz's default
# and keeps the per-block overhead well below a millisecond at 44.1kHz.
_BLOCK_SIZE = 1024

class SfizzRenderer:
    """Feeds a parsed MIDI stream into a pysfizz Synth and collects stereo blocks.

    Kept as a plain class (no asyncio) so the whole render runs inside a thread
    executor and the pysfizz C calls stay off the event loop. Takes a
    pre-loaded Synth so SFZ parsing can be cached across renders.
    """
    def __init__(self, synth: Any, sample_rate: int, block_size: int = _BLOCK_SIZE):
        self.synth = synth
        self.sample_rate = sample_rate
        self.block_size = block_size

    def render(self, midi_path: str, channels: int, gain: float, tail: float) -> bytes:
        import numpy as np

        events = self._read_events(midi_path)

        if not events:
            return b""

        end_frame = events[-1][0] + int(round(tail * self.sample_rate))
        left_blocks: List[np.ndarray] = []
        right_blocks: List[np.ndarray] = []
        event_index = 0

        for block_start in range(0, end_frame, self.block_size):
            while event_index < len(events) and events[event_index][0] < block_start + self.block_size:
                frame, message = events[event_index]
                self._dispatch_message(message, frame - block_start)
                event_index += 1

            left, right = self.synth.render_block()
            left_blocks.append(left)
            right_blocks.append(right)

        # pysfizz emits float32 samples in [-1, 1] as two 1-D arrays per block.
        waveform = np.stack([np.concatenate(left_blocks), np.concatenate(right_blocks)], axis=1)

        if channels == 1:
            waveform = waveform.mean(axis=1)

        if gain != 1.0:
            waveform = waveform * gain

        pcm_bytes, _ = encode_waveform_to_pcm(waveform, format="s16le")

        return pcm_bytes

    def _read_events(self, midi_path: str) -> List[Tuple[int, Any]]:
        import mido

        events: List[Tuple[int, Any]] = []
        seconds = 0.0

        for message in mido.MidiFile(midi_path):
            seconds += message.time

            if message.is_meta:
                continue

            if message.type in ("note_on", "note_off", "control_change"):
                events.append((int(round(seconds * self.sample_rate)), message))

        return events

    def _dispatch_message(self, message: Any, delay: int) -> None:
        # sfizz is single-channel (one SFZ = one instrument), so MIDI channel
        # is ignored — any note on any channel plays through this instrument.
        if message.type == "control_change":
            self.synth.cc(delay, message.control, message.value)

            return

        if message.type == "note_on" and message.velocity > 0:
            self.synth.note_on(delay, message.note, message.velocity)

            return

        # Zero-velocity note_on is the MIDI idiom for note_off.
        self.synth.note_off(delay, message.note, 0)

class SfizzMusicRendererAction(MusicRendererAction):
    config: SfizzMusicRendererActionConfig

    def __init__(self, owner: ComponentService, config: MusicRendererActionConfig, driver: SfizzMusicRendererDriver):
        super().__init__(owner, config)

        self.driver = driver

    async def _render_batch(
        self,
        scores: List[Any],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PcmStreamResource]:
        return await asyncio.gather(*[
            self._render(score, params, cancellation_token) for score in scores
        ])

    async def _render(
        self,
        score: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> PcmStreamResource:
        path, spooled = await self._resolve_score_path(score)

        try:
            pcm_bytes = await self.driver.render(
                midi_path=path,
                instrument=params["instrument"],
                sample_rate=params["sample_rate"],
                channels=params["channels"],
                gain=params["gain"],
                tail=params["tail"],
            )
        finally:
            if spooled:
                try:
                    os.remove(path)
                except FileNotFoundError:
                    pass

        return PcmStreamResource(pcm_bytes, attrs={
            "sample_rate": params["sample_rate"],
            "channels":    params["channels"],
            "bit_depth":   16,
            "format":      "s16le",
        })

    async def _resolve_score_path(self, score: Any) -> Tuple[str, bool]:
        if not isinstance(score, StreamResource):
            score = await resolve_stream_resource(score)

        if isinstance(score, FileStreamResource):
            return os.path.expanduser(score.path), False

        return await save_stream_to_temporary_file(score, "mid"), True


@register_music_renderer_driver(MusicRendererDriverType.SFIZZ)
class SfizzMusicRendererDriver(MusicRendererDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self._instruments: Dict[str, SfizzMusicRendererInstrumentConfig] = {
            instrument.id: instrument for instrument in self.config.instruments
        }

        # Keyed by (instrument id, sample_rate) because pysfizz bakes the
        # sample rate into each Synth at construction; a second rate for the
        # same instrument needs its own loaded instance. Value: (synth, lock)
        # — the inner lock serializes concurrent renders on that Synth.
        self._synths: Dict[Tuple[str, int], Tuple[Any, asyncio.Lock]] = {}
        self._synths_lock = asyncio.Lock()

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "pysfizz", "mido", "numpy" ]

    async def _teardown(self) -> None:
        self._synths.clear()

    async def render(
        self,
        midi_path: str,
        instrument: Optional[str],
        sample_rate: int,
        channels: int,
        gain: float,
        tail: float,
    ) -> bytes:
        instrument = self._resolve_instrument(instrument)
        synth, synth_lock = await self._acquire_synth(instrument, sample_rate)

        async with synth_lock:
            def _render() -> bytes:
                return SfizzRenderer(synth, sample_rate).render(
                    midi_path=midi_path,
                    channels=channels,
                    gain=gain,
                    tail=tail,
                )

            return await self._run_in_executor(_render)

    async def _run(self, action: MusicRendererActionConfig, context: ComponentActionContext) -> Any:
        return await SfizzMusicRendererAction(
            self.owner,
            action,
            self,
        ).run(context)

    async def _acquire_synth(
        self,
        instrument: SfizzMusicRendererInstrumentConfig,
        sample_rate: int,
    ) -> Tuple[Any, asyncio.Lock]:
        key = (instrument.id, sample_rate)

        async with self._synths_lock:
            if key not in self._synths:
                synth = await self._run_in_executor(self._load_synth, instrument.path, sample_rate)
                self._synths[key] = (synth, asyncio.Lock())

            return self._synths[key]

    def _resolve_instrument(self, instrument: Optional[str]) -> SfizzMusicRendererInstrumentConfig:
        if instrument is None:
            return self.config.instruments[0]

        if instrument not in self._instruments:
            raise LookupError(f"Instrument not found: {instrument!r}")

        return self._instruments[instrument]

    @staticmethod
    def _load_synth(path: str, sample_rate: int) -> Any:
        # Use the raw ctypes binding rather than pysfizz.Synth: the public
        # wrapper hides note_on/note_off/cc/render_block, which we need to
        # drive the synth event-by-event. enable_freewheeling() switches to
        # offline mode so render_block() doesn't try to keep real-time pace.
        from pysfizz import _sfizz

        synth = _sfizz.Synth(sample_rate, _BLOCK_SIZE)
        synth.enable_freewheeling()

        if not synth.load_sfz_file(os.path.expanduser(path)):
            raise ValueError(f"Failed to load SFZ file: {path!r}")

        return synth
