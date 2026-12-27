from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Dict, Optional, List, Iterator, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import ModelComponentConfig, SileroVoiceActivityDetectionModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, VoiceActivityDetectionModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.audio import AudioBufferStreamer, PcmStreamResource
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.utils.audio import encode_waveform_to_pcm
from mindor.core.utils.numpy.buffers import FrameRingBuffer
from ......base import ComponentActionContext
from ....base import ModelTaskDriver
from ..common import VoiceActivityDetectionTaskAction, VoiceSegmenter

if TYPE_CHECKING:
    import numpy as np
    import torch

_WINDOW_SIZE_SAMPLES_16K = 512
_WINDOW_SIZE_SAMPLES_8K  = 256

class SileroVoiceActivityDetectionTaskAction(VoiceActivityDetectionTaskAction):
    config: VoiceActivityDetectionModelActionConfig
    driver: SileroVoiceActivityDetectionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: VoiceActivityDetectionModelActionConfig,
        driver: SileroVoiceActivityDetectionTaskDriver,
        model: Any,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver, device)

        self.model: Any = model

    async def _detect_batch(
        self,
        audios: List[MediaSource],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Union[List[Dict[str, Any]], List[AsyncIterator[Dict[str, Any]]]]:
        import numpy as np

        sample_rate = int(params["sample_rate"])
        sources, window_size = await self._preprocess_audio(audios, sample_rate, streaming)

        # Partition into fully-loaded waveforms (need executor offload for the
        # sync silero call) and streamable frame iterators (native async).
        collect_indices: List[int] = []
        collect_waveforms: List[np.ndarray] = []
        results: List[Any] = [ None ] * len(sources)

        for index, source in enumerate(sources):
            if isinstance(source, np.ndarray):
                collect_indices.append(index)
                collect_waveforms.append(source)
            else:
                results[index] = self._stream_detections(source, window_size, sample_rate, params)

        if collect_waveforms:
            def _collect() -> List[List[Dict[str, Any]]]:
                return [ self._collect_detections(waveform, sample_rate, params) for waveform in collect_waveforms ]

            batch_segments = await self._run_in_executor(_collect)

            for index, segments in zip(collect_indices, batch_segments):
                if streaming:
                    # Streaming requested but source not consumable frame-by-frame:
                    # yield the batch segments one by one to preserve the
                    # AsyncIterator interface expected by downstream jobs.
                    async def _stream_chunk_generator(segments=segments):
                        for segment in segments:
                            yield { "type": "segment", **segment }

                    results[index] = _stream_chunk_generator()
                else:
                    results[index] = { "segments": segments }

        return results

    async def _preprocess_audio(
        self,
        audios: List[MediaSource],
        sample_rate: int,
        streaming: bool,
    ) -> Tuple[List[Union[np.ndarray, AsyncIterator[np.ndarray]]], int]:
        import numpy as np

        window_size = self._resolve_window_size(sample_rate)
        waveforms: List[Union[np.ndarray, AsyncIterator[np.ndarray]]] = []

        for audio in audios:
            if streaming:
                async def _stream_waveform_generator(audio=audio):
                    async for chunk in AudioBufferStreamer(audio, sample_rate=sample_rate, channel="mono", frame_size=window_size):
                        yield chunk.waveform
                waveforms.append(_stream_waveform_generator())
            else:
                audio = await AudioBufferStreamer(audio, channel="mono", sample_rate=sample_rate).collect()
                waveforms.append(audio.waveform)

        return waveforms, window_size

    def _collect_detections(
        self,
        waveform: np.ndarray,
        sample_rate: int,
        params: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        from silero_vad import get_speech_timestamps
        import torch

        tensor = torch.from_numpy(waveform)
        timestamps = get_speech_timestamps(
            tensor,
            self.model,
            sampling_rate=sample_rate,
            threshold=float(params["threshold"]),
            min_speech_duration_ms=int(params["min_speech_duration"] * 1000),
            max_speech_duration_s=params["max_speech_duration"] if params["max_speech_duration"] is not None else float("inf"),
            min_silence_duration_ms=int(params["min_silence_duration"] * 1000),
            speech_pad_ms=int(params["speech_padding_time"] * 1000),
            return_seconds=False,
        )

        return [ self._build_segment(tensor, timestamp, sample_rate, params["return_audio"]) for timestamp in timestamps ]

    async def _stream_detections(
        self,
        frames: AsyncIterator[np.ndarray],
        window_size: int,
        sample_rate: int,
        params: Dict[str, Any],
    ) -> AsyncIterator[Dict[str, Any]]:
        import torch

        segmenter = self._create_segmenter(sample_rate, params)
        offset = 0  # samples consumed so far

        if params["return_audio"]:
            frame_buffer = FrameRingBuffer(window_size)
        else:
            frame_buffer = None

        self.model.reset_states()

        try:
            with torch.no_grad():
                async for frame in frames:
                    tensor = torch.from_numpy(frame)
                    prob = self.model(tensor, sample_rate).item()

                    if params["return_audio"]:
                        frame_buffer.append(frame)

                    segment = segmenter.feed(prob, offset)

                    if segment is not None:
                        # audio_length = samples consumed so far (current frame already appended);
                        # clamps trailing pad to what we actually have.
                        chunk = {
                            "type": "segment",
                            **self._build_padded_segment(
                                *segment,
                                offset + window_size,
                                sample_rate,
                                segmenter.speech_pad_samples,
                            )
                        }

                        if params["return_audio"]:
                            padded_start = max(0, segment[0] - segmenter.speech_pad_samples)
                            padded_end = min(offset + window_size, segment[1] + segmenter.speech_pad_samples)
                            chunk["audio"] = _encode_pcm_segment(frame_buffer.extract(padded_start, padded_end), sample_rate)
                            # Retain the last speech_pad_samples for the next trigger's pre-pad —
                            # trimming to padded_end would discard lookback when 2*pad > min_silence.
                            frame_buffer.trim_before(offset + window_size - segmenter.speech_pad_samples)

                        yield chunk
                    elif not segmenter.triggered and segmenter.temp_end == 0:
                        if params["return_audio"]:
                            # Idle: retain only speech_pad_samples of lookback for the next trigger.
                            frame_buffer.trim_before(offset + window_size - segmenter.speech_pad_samples)

                    offset += window_size

            trailing = segmenter.flush(offset)

            if trailing is not None:
                chunk = {
                    "type": "segment",
                    **self._build_padded_segment(
                        *trailing,
                        offset,
                        sample_rate,
                        segmenter.speech_pad_samples,
                    )
                }

                if params["return_audio"]:
                    padded_start = max(0, trailing[0] - segmenter.speech_pad_samples)
                    padded_end = min(offset, trailing[1] + segmenter.speech_pad_samples)
                    chunk["audio"] = _encode_pcm_segment(frame_buffer.extract(padded_start, padded_end), sample_rate)

                yield chunk
        finally:
            self.model.reset_states()

    def _resolve_window_size(self, sample_rate: int) -> int:
        if sample_rate == 16000:
            return _WINDOW_SIZE_SAMPLES_16K

        if sample_rate == 8000:
            return _WINDOW_SIZE_SAMPLES_8K

        raise ValueError(f"Silero VAD supports only 8000 or 16000 Hz; got sample_rate={sample_rate}")

    def _create_segmenter(self, sample_rate: int, params: Dict[str, Any]) -> VoiceSegmenter:
        threshold = float(params["threshold"])

        return VoiceSegmenter(
            threshold=threshold,
            neg_threshold=max(threshold - 0.15, 0.01),
            min_speech_samples=int(params["min_speech_duration"] * sample_rate),
            min_silence_samples=int(params["min_silence_duration"] * sample_rate),
            speech_pad_samples=int(params["speech_padding_time"] * sample_rate),
        )

    def _build_segment(
        self,
        waveform: torch.Tensor,
        timestamp: Dict[str, int],
        sample_rate: int,
        return_audio: bool,
    ) -> Dict[str, Any]:
        start_sample = int(timestamp["start"])
        end_sample = int(timestamp["end"])

        segment: Dict[str, Any] = {
            "start_time": start_sample / sample_rate,
            "end_time":   end_sample / sample_rate,
            "confidence": self._compute_confidence(waveform, start_sample, end_sample, sample_rate),
        }

        # silero's returned timestamps already include its own speech_pad_ms, so
        # the slice below carries the full padded segment.
        if return_audio:
            clamped_start = max(0, start_sample)
            clamped_end = min(int(waveform.shape[-1]), end_sample)
            segment["audio"] = _encode_pcm_segment(waveform[clamped_start:clamped_end], sample_rate)

        return segment

    def _build_padded_segment(
        self,
        start_sample: int,
        end_sample: int,
        probs: List[float],
        audio_length: int,
        sample_rate: int,
        pad_samples: int,
    ) -> Dict[str, Any]:
        padded_start = max(0, start_sample - pad_samples)
        padded_end   = min(audio_length, end_sample + pad_samples)

        return {
            "start_time": padded_start / sample_rate,
            "end_time":   padded_end / sample_rate,
            "confidence": float(sum(probs) / len(probs)) if probs else 0.0,
        }

    def _compute_confidence(self, waveform: torch.Tensor, start_sample: int, end_sample: int, sample_rate: int) -> float:
        import torch

        window_size = self._resolve_window_size(sample_rate)

        start_sample = max(0, start_sample)
        end_sample = min(int(waveform.shape[-1]), end_sample)

        if end_sample <= start_sample:
            return 0.0

        probs: List[float] = []
        self.model.reset_states()

        with torch.no_grad():
            for offset in range(start_sample, end_sample, window_size):
                chunk = waveform[offset:offset + window_size]
                if chunk.shape[-1] < window_size:
                    chunk = torch.nn.functional.pad(chunk, (0, window_size - chunk.shape[-1]))
                prob = self.model(chunk, sample_rate).item()
                probs.append(prob)

        self.model.reset_states()

        return float(sum(probs) / len(probs)) if probs else 0.0

class SileroVoiceActivityDetectionTaskDriver(ModelTaskDriver):
    config: SileroVoiceActivityDetectionModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchaudio"),
            "silero-vad",
            "numpy",
            "soxr"
        ]

    async def _load_model(self) -> None:
        self.model, self.device = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.device = None

    async def _load_pretrained_model(self) -> Tuple[Any, torch.device]:
        from silero_vad import load_silero_vad

        device = self._resolve_device(self.config.device)

        def _load() -> Any:
            return load_silero_vad()

        model = await self._run_in_executor(_load)

        return model, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await SileroVoiceActivityDetectionTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device
        ).run(context)

def _encode_pcm_segment(waveform: Any, sample_rate: int) -> PcmStreamResource:
    pcm_bytes, channels = encode_waveform_to_pcm(waveform, format="s16le")

    return PcmStreamResource(pcm_bytes, attrs={
        "sample_rate": sample_rate,
        "channels":    channels,
        "bit_depth":   16,
        "format":      "s16le",
    })
