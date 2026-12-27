from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Dict, Optional, List, Iterator, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import ModelComponentConfig, PyannoteSpeakerDiarizationModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, SpeakerDiarizationModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.audio import AudioBufferStreamer
from mindor.core.foundation.streaming.media import MediaSource
from ......base import ComponentActionContext
from ....base import ModelTaskDriver
from ..common import SpeakerDiarizationTaskAction
import asyncio

if TYPE_CHECKING:
    import numpy as np
    import torch

class PipelineCancelled(Exception):
    pass

class PyannoteSpeakerDiarizationTaskAction(SpeakerDiarizationTaskAction):
    config: SpeakerDiarizationModelActionConfig
    driver: PyannoteSpeakerDiarizationTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: SpeakerDiarizationModelActionConfig,
        driver: PyannoteSpeakerDiarizationTaskDriver,
        pipeline: Any,
        device: Optional[torch.device],
    ):
        super().__init__(owner, config, driver, device)

        self.pipeline: Any = pipeline

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        params["pipeline"] = self._resolve_pipeline_params(params)

        return params

    def _resolve_pipeline_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        pipeline_params: Dict[str, Any] = {}

        if params["speaker_count"] is not None:
            pipeline_params["num_speakers"] = int(params["speaker_count"])
        else:
            if params["min_speaker_count"] is not None:
                pipeline_params["min_speakers"] = int(params["min_speaker_count"])

            if params["max_speaker_count"] is not None:
                pipeline_params["max_speakers"] = int(params["max_speaker_count"])

        return pipeline_params

    async def _diarize_batch(
        self,
        audios: List[MediaSource],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Union[List[Dict[str, Any]], List[AsyncIterator[Dict[str, Any]]]]:
        waveforms = await self._preprocess_audio(audios)

        def _diarize() -> List[List[Dict[str, Any]]]:
            results: List[List[Dict[str, Any]]] = []

            for waveform, sample_rate in waveforms:
                results.append(self._diarize(waveform, sample_rate, params, cancellation_token))

            return results

        results = await self._run_in_executor(_diarize)

        if streaming:
            # Diarization needs the full audio; fake streaming by re-emitting segments.
            streams: List[AsyncIterator[Dict[str, Any]]] = []

            for segments in results:
                async def _stream_chunk_generator(segments=segments):
                    for segment in segments:
                        yield { "type": "segment", **segment }

                streams.append(_stream_chunk_generator())

            return streams

        return [ { "segments": segments } for segments in results ]

    async def _preprocess_audio(self, audios: List[MediaSource]) -> List[Tuple[np.ndarray, int]]:
        waveforms: List[Tuple[np.ndarray, int]] = []

        for audio in audios:
            audio = await AudioBufferStreamer(audio, channel="mono").collect()
            waveforms.append((audio.waveform, audio.sample_rate))

        return waveforms

    def _diarize(
        self,
        waveform: np.ndarray,
        sample_rate: int,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        import torch

        tensor = torch.from_numpy(waveform).unsqueeze(0)

        if self.device is not None:
            tensor = tensor.to(self.device)

        pipeline_params = params["pipeline"]

        if cancellation_token is not None:
            def _abort_if_cancelled(_step_name, _step_artifact, file=None, total=None, completed=None):
                if cancellation_token.is_cancelled():
                    raise PipelineCancelled()

            pipeline_params = { **pipeline_params, "hook": _abort_if_cancelled }

        try:
            with torch.no_grad():
                output = self.pipeline({ "waveform": tensor, "sample_rate": sample_rate }, **pipeline_params)
        except PipelineCancelled:
            raise asyncio.CancelledError()

        annotation = getattr(output, "speaker_diarization", output)
        segments: List[Dict[str, Any]] = []

        for turn, _, speaker in annotation.itertracks(yield_label=True):
            segments.append({
                "speaker":    str(speaker),
                "start_time": float(turn.start),
                "end_time":   float(turn.end),
                "confidence": 1.0,
            })

        segments = self._merge_segments(segments, params["merge_gap"])
        segments = [ segment for segment in segments if (segment["end_time"] - segment["start_time"]) >= params["min_segment_duration"] ]
        segments.sort(key=lambda segment: segment["start_time"])

        return segments

    def _merge_segments(self, segments: List[Dict[str, Any]], merge_gap: float) -> List[Dict[str, Any]]:
        if merge_gap > 0.0 and segments:
            segments = sorted(segments, key=lambda segment: (segment["speaker"], segment["start_time"]))
            merged: List[Dict[str, Any]] = []

            for segment in segments:
                if merged and merged[-1]["speaker"] == segment["speaker"] and segment["start_time"] - merged[-1]["end_time"] <= merge_gap:
                    merged[-1]["end_time"] = max(merged[-1]["end_time"], segment["end_time"])
                else:
                    merged.append(dict(segment))

            return merged

        return segments

class PyannoteSpeakerDiarizationTaskDriver(ModelTaskDriver):
    config: PyannoteSpeakerDiarizationModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.pipeline: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchaudio"),
            "pyannote.audio",
            "numpy",
            "soxr"
        ]

    async def _load_model(self) -> None:
        self.pipeline, self.device = await self._load_pretrained_pipeline()

    async def _unload_model(self) -> None:
        self.pipeline = None
        self.device = None

    async def _load_pretrained_pipeline(self) -> Tuple[Any, torch.device]:
        from pyannote.audio import Pipeline

        model_path = await self._provision_model(self.config.model)
        device = self._resolve_device(self.config.device)

        def _load() -> Any:
            token = self._resolve_huggingface_token(self.config.model)
            pipeline = Pipeline.from_pretrained(model_path, token=token)

            if pipeline is None:
                raise RuntimeError(f"Failed to load pyannote pipeline '{model_path}'. Verify the HuggingFace token has access to the gated model.")

            pipeline.to(device)

            return pipeline

        pipeline = await self._run_in_executor(_load)

        return pipeline, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await PyannoteSpeakerDiarizationTaskAction(
            self.owner,
            action,
            self,
            self.pipeline,
            self.device
        ).run(context)
