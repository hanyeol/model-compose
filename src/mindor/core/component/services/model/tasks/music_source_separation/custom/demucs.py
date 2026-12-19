from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Dict, Optional, List, Any
from mindor.dsl.schema.component import ModelComponentConfig, DemucsMusicSourceSeparationModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, DemucsMusicSourceSeparationModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.audio import PcmStreamResource, AudioBufferStreamer
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.utils.audio import encode_waveform_to_pcm
from ......base import ComponentActionContext
from ....base import ModelTaskDriver
from ..common import MusicSourceSeparationTaskAction

if TYPE_CHECKING:
    import numpy as np
    import torch

class DemucsMusicSourceSeparationTaskAction(MusicSourceSeparationTaskAction):
    config: DemucsMusicSourceSeparationModelActionConfig
    driver: DemucsMusicSourceSeparationTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: DemucsMusicSourceSeparationModelActionConfig,
        driver: DemucsMusicSourceSeparationTaskDriver,
        model: Any,
        sample_rate: int,
        sources: List[str],
        device: Optional[torch.device],
        precision: Optional[Any] = None,
    ):
        super().__init__(owner, config, driver, device, precision)

        self.model: Any = model
        self.sample_rate: int = sample_rate
        self.sources: List[str] = sources

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        shifts = await context.render_scalar(self.config.params.shifts, int)

        params.update({
            "shifts": shifts,
        })

        return params

    async def _separate_batch(
        self,
        audios: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        from demucs.apply import apply_model
        import numpy as np
        import torch

        # Demucs models expect stereo audio at their native sample rate.
        waveforms = await self._preprocess_audio(audios)

        def _separate() -> List[Any]:
            return [ self._separate(waveform, params) for waveform in waveforms ]

        return await self._run_in_executor(_separate)

    async def _preprocess_audio(self, audios: List[MediaSource]) -> List[np.ndarray]:
        waveforms: List[np.ndarray] = []

        for audio in audios:
            # channel=None keeps the original layout so stereo mixes stay stereo;
            # mono comes back as (samples,) and is expanded in _separate below.
            audio = await AudioBufferStreamer(audio, sample_rate=self.sample_rate).collect()
            waveforms.append(audio.waveform)

        return waveforms

    def _separate(self, waveform: np.ndarray, params: Dict[str, Any]) -> Any:
        import numpy as np
        import torch
        from demucs.apply import apply_model

        # AudioBufferStreamer.collect() returns (samples,) for mono and
        # (channels, samples) otherwise. Demucs expects stereo, so mono is
        # duplicated to both channels.
        tensor = torch.from_numpy(np.ascontiguousarray(waveform, dtype=np.float32))

        if tensor.dim() == 1:
            tensor = tensor.unsqueeze(0).repeat(2, 1)
        elif tensor.shape[0] == 1:
            tensor = tensor.repeat(2, 1)

        tensor = tensor.unsqueeze(0)  # (1, channels, samples)

        if self.device is not None:
            tensor = tensor.to(self.device)

        apply_params: Dict[str, Any] = { "device": self.device }

        if params["overlap"] is not None:
            apply_params["overlap"] = params["overlap"]

        if params["shifts"] is not None:
            apply_params["shifts"] = params["shifts"]

        with torch.no_grad(), self._autocast_context(self.device, self.precision):
            estimates = apply_model(self.model, tensor, **apply_params)

        # estimates shape: (batch=1, sources, channels, samples)
        estimates = estimates.squeeze(0).float().cpu()

        stems = self._resolve_selected_stems(params["stems"])
        sample_rate = params["sample_rate"] or self.sample_rate

        return self._build_separation_result(estimates, stems, sample_rate)

    def _resolve_selected_stems(self, wanted_stems: Optional[List[str]]) -> List[Tuple[str, int]]:
        stem_indices: Dict[str, int] = { name: index for index, name in enumerate(self.sources) }

        if not wanted_stems:
            return list(stem_indices.items())

        stems: List[Tuple[str, int]] = []

        for name in wanted_stems:
            if name not in stem_indices:
                raise ValueError(f"Stem '{name}' is not produced by this Demucs model. Available: {self.sources}")

            stems.append((name, stem_indices[name]))

        return stems

    def _build_separation_result(self, estimates: Any, stems: List[Tuple[str, int]], sample_rate: int) -> Any:
        result: Dict[str, PcmStreamResource] = {}

        for name, index in stems:
            waveform = estimates[index].numpy()
            frames, channels = encode_waveform_to_pcm(waveform)
            result[name] = PcmStreamResource(frames, {
                "sample_rate": str(sample_rate),
                "channels":    str(channels),
                "bit_depth":   "16",
            })

        if len(result) == 1:
            return next(iter(result.values()))

        return result

class DemucsMusicSourceSeparationTaskDriver(ModelTaskDriver):
    config: DemucsMusicSourceSeparationModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[Any] = None
        self.sample_rate: int = 44100
        self.sources: List[str] = []
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *torch_requirements("torch", "torchaudio"),
            "demucs",
            "numpy",
            "soxr"
        ]

    async def _load_model(self) -> None:
        self.model, self.sample_rate, self.sources, self.device = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.sources = []
        self.device = None

    async def _load_pretrained_model(self) -> Tuple[Any, int, List[str], torch.device]:
        from demucs.pretrained import get_model

        device = self._resolve_device(self.config.device)

        def _load() -> Tuple[Any, int, List[str]]:
            model = get_model(self.config.model.name)

            if model is None:
                raise RuntimeError(f"Failed to load Demucs model '{self.config.model.name}'.")

            model.to(device)
            model.eval()

            sample_rate = int(getattr(model, "samplerate", 44100))
            sources = list(getattr(model, "sources", [ "drums", "bass", "other", "vocals" ]))

            return model, sample_rate, sources

        model, sample_rate, sources = await self._run_in_executor(_load)

        return model, sample_rate, sources, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await DemucsMusicSourceSeparationTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.sample_rate,
            self.sources,
            self.device,
            self.config.precision,
        ).run(context)
