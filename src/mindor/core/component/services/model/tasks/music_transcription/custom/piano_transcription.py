from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Dict, Optional, List, Any
from mindor.dsl.schema.component import ModelComponentConfig, PianoTranscriptionMusicTranscriptionModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, PianoTranscriptionMusicTranscriptionModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.model_cache import model_cache_dir
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.audio import AudioBufferStreamer
from mindor.core.foundation.streaming.bytes import BytesStreamResource
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.url import download_to_file
from mindor.core.utils.files import get_temporary_path
from mindor.core.logger import logging
from ......base import ComponentActionContext
from ....base import ModelTaskDriver
from ..common import MusicTranscriptionTaskAction, MusicTranscriptNotes
from pathlib import Path
import os

if TYPE_CHECKING:
    from piano_transcription_inference import PianoTranscription
    import numpy as np
    import torch

# Upstream piano_transcription_inference downloads this checkpoint on first use by
# shelling out to `wget`, which is absent on macOS and fails silently. We fetch
# it ourselves and hand the path to the library so its download path never runs.
_PIANO_TRANSCRIPTION_CHECKPOINT_URL = "https://zenodo.org/record/4034264/files/CRNN_note_F1=0.9677_pedal_F1=0.9186.pth?download=1"

# ByteDance's model was trained on 16 kHz mono piano recordings; feeding anything
# else silently degrades note recall.
_PIANO_TRANSCRIPTION_SAMPLE_RATE = 16000

class PianoTranscriptionTaskActionImpl(MusicTranscriptionTaskAction):
    driver: PianoTranscriptionMusicTranscriptionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: PianoTranscriptionMusicTranscriptionModelActionConfig,
        driver: PianoTranscriptionMusicTranscriptionTaskDriver,
        transcriptor: PianoTranscription,
        device: Optional[torch.device],
    ):
        super().__init__(owner, config, driver, device)

        self.transcriptor: PianoTranscription = transcriptor

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        offset_threshold       = await context.render_scalar(self.config.params.offset_threshold, float)
        pedal_offset_threshold = await context.render_scalar(self.config.params.pedal_offset_threshold, float)

        params.update({
            "offset_threshold":       offset_threshold,
            "pedal_offset_threshold": pedal_offset_threshold,
        })

        return params

    async def _transcribe_batch(
        self,
        audios: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        waveforms = await self._preprocess_audio(audios)

        def _transcribe() -> List[Any]:
            return [ self._transcribe(waveform, params) for waveform in waveforms ]

        return await self._run_in_executor(_transcribe)

    async def _preprocess_audio(self, audios: List[MediaSource]) -> List[np.ndarray]:
        waveforms: List[np.ndarray] = []

        for audio in audios:
            buffer = await AudioBufferStreamer(audio, sample_rate=_PIANO_TRANSCRIPTION_SAMPLE_RATE, channel="mono").collect()
            waveforms.append(buffer.waveform)

        return waveforms

    def _transcribe(self, waveform: np.ndarray, params: Dict[str, Any]) -> Dict[str, Any]:
        import numpy as np

        waveform = np.ascontiguousarray(waveform, dtype=np.float32)
        duration = float(waveform.shape[-1]) / _PIANO_TRANSCRIPTION_SAMPLE_RATE

        # PianoTranscription stashes thresholds as instance attributes and reads
        # them fresh at each transcribe() call, so pushing per-request overrides
        # here works without rebuilding the model. Restore the previous values
        # after the call so concurrent requests aren't affected.
        # Note: upstream misspells `offset_threshold` as `offset_threshod`.
        threshold_overrides = {
            "onset_threshold":        params["onset_threshold"],
            "offset_threshod":        params["offset_threshold"],
            "frame_threshold":        params["frame_threshold"],
            "pedal_offset_threshold": params["pedal_offset_threshold"],
        }
        saved_thresholds: Dict[str, Any] = {}

        for name, value in threshold_overrides.items():
            if value is not None and hasattr(self.transcriptor, name):
                saved_thresholds[name] = getattr(self.transcriptor, name)
                setattr(self.transcriptor, name, value)

        # piano_transcription_inference writes MIDI to a file path unconditionally
        # (no in-memory API), so we always spool to a temp file even when the
        # caller opted out of `return_midi`. We only read the bytes back when the
        # caller actually wants the MIDI.
        midi_path = get_temporary_path(extension="mid", reserve_file=True)
        midi_bytes: Optional[bytes] = None

        try:
            # piano_transcription_inference returns a dict of
            # { output_dict, est_note_events, est_pedal_events }. We only need
            # the note events; pedal events are baked into the MIDI file the
            # library writes.
            result = self.transcriptor.transcribe(waveform, midi_path)
            note_events = result.get("est_note_events") or []

            if params["return_midi"]:
                with open(midi_path, "rb") as f:
                    midi_bytes = f.read()
        finally:
            for name, value in saved_thresholds.items():
                setattr(self.transcriptor, name, value)

            try:
                os.remove(midi_path)
            except OSError:
                pass

        return self._build_transcription_result(midi_bytes, note_events, duration, params)

    def _build_transcription_result(
        self,
        midi_bytes: Optional[bytes],
        note_events: List[Dict[str, Any]],
        duration: float,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        result: Dict[str, Any] = {}

        if params["return_midi"] and midi_bytes is not None:
            result["midi"] = BytesStreamResource(midi_bytes, content_type="audio/midi", filename="transcription.mid")

        if params["return_notes"]:
            notes: List[Dict[str, Any]] = []

            for event in note_events:
                notes.append({
                    "start_time": float(event.get("onset_time", 0.0)),
                    "end_time":   float(event.get("offset_time", 0.0)),
                    "pitch":      int(event.get("midi_note", 0)),
                    "velocity":   float(event.get("velocity", 0.0)) / 128.0,
                })

            result["notes"] = MusicTranscriptNotes(notes)

        if params["return_metadata"]:
            result["duration"] = duration

        return result

class PianoTranscriptionMusicTranscriptionTaskDriver(ModelTaskDriver):
    config: PianoTranscriptionMusicTranscriptionModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.transcriptor: Optional[PianoTranscription] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch"),
            "piano_transcription_inference",
            "audioread",
            "numpy",
            "soxr"
        ]

    async def _load_model(self) -> None:
        self.transcriptor, self.device = await self._load_transcriptor()

    async def _unload_model(self) -> None:
        self.transcriptor = None
        self.device = None

    async def _load_transcriptor(self) -> Tuple[PianoTranscription, torch.device]:
        from piano_transcription_inference import PianoTranscription

        device = self._resolve_device(self.config.device)
        checkpoint_path = await self._resolve_checkpoint_path()

        def _load() -> PianoTranscription:
            return PianoTranscription(device=str(device), checkpoint_path=checkpoint_path)

        transcriptor = await self._run_in_executor(_load)

        return transcriptor, device

    async def _resolve_checkpoint_path(self) -> str:
        cache_root = Path(model_cache_dir())
        checkpoint_path = cache_root / "piano_transcription" / "note_F1=0.9677_pedal_F1=0.9186.pth"

        if not checkpoint_path.exists():
            logging.info(f"Downloading piano-transcription checkpoint from {_PIANO_TRANSCRIPTION_CHECKPOINT_URL}")

            # Zenodo returns 403 to the shared HttpClient's default OS-browser
            # User-Agent (Safari on macOS, Edge on Windows). Identify as a
            # programmatic client so the download succeeds on every platform.
            await download_to_file(
                _PIANO_TRANSCRIPTION_CHECKPOINT_URL,
                checkpoint_path,
                headers={ "User-Agent": "mindor-agent" },
            )

        return str(checkpoint_path)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await PianoTranscriptionTaskActionImpl(
            self.owner,
            action,
            self,
            self.transcriptor,
            self.device,
        ).run(context)
