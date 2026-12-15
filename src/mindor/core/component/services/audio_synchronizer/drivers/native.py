from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Dict, List, Tuple, Any, Union
from mindor.dsl.schema.component import AudioSynchronizerComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import AudioSynchronizerActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.resources import read_stream_to_buffer
from mindor.core.foundation.variable.media import MediaArrayValue
from mindor.core.utils.soundfile.audio import load_pcm_samples
from ....action.media import MediaInputPathResolver
from ..base import AudioSynchronizerDriver, AudioSynchronizerDriverType, register_audio_synchronizer_driver
from ..base import ComponentActionContext
from .common import AudioSynchronizerAction
import asyncio, os

if TYPE_CHECKING:
    import numpy as np

class NativeAudioSynchronizerAction(AudioSynchronizerAction):
    async def _synchronize_batch(
        self,
        sources: List[MediaArrayValue],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[List[Dict[str, Any]]]:
        return await asyncio.gather(*[
            self._synchronize(sources_, params, cancellation_token) for sources_ in sources
        ])

    async def _synchronize(
        self,
        sources: MediaArrayValue,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[List[Dict[str, Any]]]:
        sources: List[MediaSource] = await sources.collect()

        if len(sources) == 0:
            return []

        sample_rate = params["sample_rate"]
        samples = [ samples_ for samples_, _ in await asyncio.gather(*[
            self._load_pcm_samples(source, sample_rate) for source in sources
        ]) ]

        reference = samples[0]
        reference_duration = reference.size / sample_rate

        # The reference is trivially aligned to itself and always reported as a
        # single full-span segment with zero offset.
        results: List[List[Dict[str, Any]]] = [
            [ { "start": 0.0, "end": reference_duration, "offset": 0.0, "confidence": 1.0 } ]
        ]

        # Each signal aligns against the reference independently; the FFT loop
        # runs in an executor thread so the event loop stays responsive.
        for signal in samples[1:]:
            if cancellation_token is not None and cancellation_token.is_cancelled():
                raise asyncio.CancelledError()

            results.append(await self._run_in_executor(self._align, reference, signal, sample_rate, params))

        return results

    async def _load_pcm_samples(self, source: MediaSource, sample_rate: int) -> Tuple[np.ndarray, int]:
        input_path, spooled = await MediaInputPathResolver().resolve(source, streamable_media=[ "audio" ])

        try:
            if input_path is None:
                audio = await read_stream_to_buffer(source.stream)
            else:
                audio = input_path

            return await self._run_in_executor(load_pcm_samples, audio, True, sample_rate)
        finally:
            if spooled:
                try:
                    os.remove(input_path)
                except FileNotFoundError:
                    pass

    def _align(
        self,
        reference: np.ndarray,
        signal: np.ndarray,
        sample_rate: int,
        params: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Return the list of {start, end, offset, confidence} segments that
        align ``signal`` with ``reference``. ``start``/``end`` are seconds on
        the reference timeline; a positive ``offset`` means ``signal`` plays
        the same content later than ``reference`` inside that segment.
        """
        import numpy as np

        window_length        = params["window_length"]
        step_length          = params["step_length"]
        min_segment_duration = params["min_segment_duration"]
        max_offset           = params["max_offset"]
        offset_tolerance     = params["offset_tolerance"]
        min_peak_ratio       = params["min_peak_ratio"]
        merge_gap            = params["merge_gap"]

        if reference.size == 0 or signal.size == 0:
            return []

        reference_duration = reference.size / sample_rate

        # Single-window fallback: when `window_length` is omitted or exceeds the
        # reference, there is nothing to vote over — report the classical full-
        # signal alignment as one segment covering the entire reference.
        if window_length is None or int(window_length * sample_rate) >= reference.size:
            offset, confidence = self._compute_offset(reference, signal, sample_rate)
            return [ { "start": 0.0, "end": reference_duration, "offset": offset, "confidence": confidence } ]

        window_samples = int(window_length * sample_rate)
        step_samples   = max(1, int(step_length * sample_rate))
        valid_lags     = signal.size - window_samples + 1

        if valid_lags <= 0:
            return []

        max_offset_samples = int(max_offset * sample_rate) if max_offset is not None else None
        signal_centered    = signal - signal.mean()

        # In full-range mode the signal's FFT is pre-computed once and reused
        # by every reference window; in bounded mode each window FFTs only a
        # local slice around its `start`, so per-iteration FFT sizes shrink
        # with `max_offset` and no shared signal FFT is needed.
        if max_offset_samples is None:
            fft_size   = 1 << (window_samples + signal.size - 1).bit_length()
            signal_fft = np.fft.rfft(signal_centered, fft_size)

        # Per-window observations: (center_time_s, delay_s, peak_ratio, confidence_0_1)
        windows: List[Tuple[float, float, float, float]] = []

        for start in range(0, reference.size - window_samples + 1, step_samples):
            reference_window   = reference[start:start + window_samples]
            reference_centered = reference_window - reference_window.mean()
            reference_norm     = float(np.linalg.norm(reference_centered))

            if max_offset_samples is None:
                # Full-range cross-correlation of (ref_window, signal); the
                # valid section — positions where ref_window lies entirely
                # inside signal — starts at `window_samples - 1` and spans
                # `valid_lags` samples.
                correlation = np.fft.irfft(
                    np.fft.rfft(reference_centered[::-1], fft_size) * signal_fft,
                    fft_size,
                )[window_samples - 1 : window_samples - 1 + valid_lags]
                signal_offset = 0
            else:
                # Bounded search: FFT only the signal slice within ±max_offset
                # of this window's reference position. `signal_offset` tracks
                # where the correlation's index 0 sits in the full signal.
                signal_lo    = max(0, start - max_offset_samples)
                signal_hi    = min(signal.size, start + window_samples + max_offset_samples)
                signal_slice = signal_centered[signal_lo:signal_hi]
                search_lags  = signal_slice.size - window_samples + 1

                if search_lags <= 0:
                    continue

                local_fft_size = 1 << (window_samples + signal_slice.size - 1).bit_length()
                correlation = np.fft.irfft(
                    np.fft.rfft(reference_centered[::-1], local_fft_size) * np.fft.rfft(signal_slice, local_fft_size),
                    local_fft_size,
                )[window_samples - 1 : window_samples - 1 + search_lags]
                signal_offset = signal_lo

            peak_index = int(np.argmax(np.abs(correlation)))
            peak_value = float(correlation[peak_index])

            # Parabolic interpolation around the peak for sub-sample precision.
            lag = float(peak_index)
            if 0 < peak_index < correlation.size - 1:
                y0, y1, y2 = correlation[peak_index - 1], correlation[peak_index], correlation[peak_index + 1]
                denom = (y0 - 2 * y1 + y2)

                if denom != 0:
                    lag -= 0.5 * (y0 - y2) / denom

            # Translate the correlation-local lag back to an absolute signal
            # sample index, then measure how far it drifted from the reference
            # window's own start position.
            signal_position = signal_offset + lag
            delay = (signal_position - start) / sample_rate

            std = float(np.std(correlation))
            peak_ratio = abs(peak_value) / std if std > 0 else 0.0

            # Normalized peak correlation at the matched position bounds the
            # confidence in [0, 1] so it compares across windows and sources.
            signal_window = signal_centered[signal_offset + peak_index : signal_offset + peak_index + window_samples]
            signal_norm   = float(np.linalg.norm(signal_window))
            confidence    = (abs(peak_value) / (reference_norm * signal_norm)) if (reference_norm * signal_norm) > 0 else 0.0
            confidence    = max(0.0, min(1.0, confidence))

            center = (start + window_samples / 2) / sample_rate
            windows.append((center, delay, peak_ratio, confidence))

        if not windows:
            return []

        # Every window — accepted or not — votes for its best delay, binned to
        # `offset_tolerance`. A sustained drift across the source shows up as a
        # tall bin whose vote count matches the duration it covers.
        votes: Dict[int, int] = {}

        for _, delay, _, _ in windows:
            bin_key = int(round(delay / offset_tolerance))
            votes[bin_key] = votes.get(bin_key, 0) + 1

        # The duration requirement translates into the vote count a bin needs
        # to clear before it can be treated as a real sustained offset.
        min_vote_count = max(1, int(round(min_segment_duration / step_length)))
        valid_bins = { bin_key for bin_key, count in votes.items() if count >= min_vote_count }

        # Accept windows whose correlation peak is sharp enough AND whose best
        # delay lands on a bin that survived the vote.
        accepted: List[Tuple[float, float, float, int]] = []

        for center, delay, peak_ratio, confidence in windows:
            if peak_ratio < min_peak_ratio:
                continue

            bin_key = int(round(delay / offset_tolerance))

            if bin_key not in valid_bins:
                continue

            accepted.append((center, delay, confidence, bin_key))

        # Group consecutive accepted windows sharing the same bin into a run;
        # a gap wider than `merge_gap` (plus one window step) breaks the run.
        segments: List[Dict[str, Any]] = []
        run: List[Tuple[float, float, float, int]] = []
        max_center_gap = step_length + merge_gap

        for window in accepted:
            center, _, _, bin_key = window

            if run:
                last_center, _, _, last_bin = run[-1]

                if bin_key == last_bin and (center - last_center) <= max_center_gap:
                    run.append(window)
                    continue

                segments.append(self._build_segment(run, window_length, reference_duration))
                run = []

            run.append(window)

        if run:
            segments.append(self._build_segment(run, window_length, reference_duration))

        # Runs that cleared the vote gate can still fall short when clipped by
        # the edges of the reference; drop any whose final span is too short.
        return [ segment for segment in segments if (segment["end"] - segment["start"]) >= min_segment_duration ]

    @staticmethod
    def _build_segment(
        run: List[Tuple[float, float, float, int]],
        window_length: float,
        reference_duration: float,
    ) -> Dict[str, Any]:
        import numpy as np

        centers     = [ center     for center, _, _, _     in run ]
        delays      = [ delay      for _, delay, _, _      in run ]
        confidences = [ confidence for _, _, confidence, _ in run ]

        return {
            "start":      max(0.0, centers[0] - window_length / 2),
            "end":        min(reference_duration, centers[-1] + window_length / 2),
            "offset":     float(np.median(delays)),
            "confidence": float(np.mean(confidences)),
        }

    @staticmethod
    def _compute_offset(reference: np.ndarray, signal: np.ndarray, sample_rate: int) -> Tuple[float, float]:
        """Return (offset_seconds, confidence) so that shifting ``signal`` by
        ``offset`` aligns it with ``reference``.

        Positive offset means ``signal`` starts later than ``reference``.
        Confidence is the normalized peak correlation coefficient in [0, 1].
        """
        import numpy as np

        if reference.size == 0 or signal.size == 0:
            return 0.0, 0.0

        reference = reference - reference.mean()
        signal    = signal - signal.mean()

        # Full-lag cross-correlation via FFT: convolving `reference` with the
        # time-reversed `signal` is equivalent to `np.correlate(ref, tgt, "full")`
        # and places lag `k - (M-1)` at index `k`.
        M = signal.size
        size = reference.size + M - 1
        fft_size = 1 << (size - 1).bit_length()

        correlation = np.fft.irfft(
            np.fft.rfft(reference, fft_size) * np.fft.rfft(signal[::-1], fft_size),
            fft_size,
        )[:size]

        peak_index = int(np.argmax(np.abs(correlation)))
        # `np.correlate` counts positive lag when the reference is shifted right
        # relative to the signal; we invert the sign so a positive offset means
        # the signal starts later than the reference.
        lag_samples = float((M - 1) - peak_index)

        # Parabolic interpolation around the peak for sub-sample precision.
        if 0 < peak_index < correlation.size - 1:
            y0, y1, y2 = correlation[peak_index - 1], correlation[peak_index], correlation[peak_index + 1]
            denom = (y0 - 2 * y1 + y2)
            if denom != 0:
                lag_samples -= 0.5 * (y0 - y2) / denom

        offset = lag_samples / sample_rate

        # Normalized peak: divide by product of L2 norms to bound in [0, 1].
        norm = float(np.linalg.norm(reference)) * float(np.linalg.norm(signal))
        confidence = float(abs(correlation[peak_index]) / norm) if norm > 0 else 0.0
        confidence = max(0.0, min(1.0, confidence))

        return float(offset), confidence

@register_audio_synchronizer_driver(AudioSynchronizerDriverType.NATIVE)
class NativeAudioSynchronizerDriver(AudioSynchronizerDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "numpy", "soundfile", "librosa" ]

    async def _run(
        self,
        action: AudioSynchronizerActionConfig,
        context: ComponentActionContext,
    ) -> Any:
        return await NativeAudioSynchronizerAction(
            self.owner,
            action
        ).run(context)
