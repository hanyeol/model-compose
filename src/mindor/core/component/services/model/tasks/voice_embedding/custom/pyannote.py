from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Dict, Optional, List, Any
from mindor.dsl.schema.component import ModelComponentConfig, PyannoteVoiceEmbeddingModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, VoiceEmbeddingModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.audio import AudioBufferStreamer
from mindor.core.foundation.streaming.media import MediaSource
from ......base import ComponentActionContext
from ....base import ModelTaskDriver
from ..common import VoiceEmbedding, VoiceEmbeddingTaskAction

if TYPE_CHECKING:
    import numpy as np
    import torch

class PyannoteVoiceEmbeddingTaskAction(VoiceEmbeddingTaskAction):
    config: VoiceEmbeddingModelActionConfig
    driver: PyannoteVoiceEmbeddingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: VoiceEmbeddingModelActionConfig,
        driver: PyannoteVoiceEmbeddingTaskDriver,
        inference: Any,
        device: Optional[torch.device],
    ):
        super().__init__(owner, config, driver)

        self.inference: Any = inference
        self.device: Optional[torch.device] = device

    async def _embed_batch(
        self,
        audios: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[VoiceEmbedding]:
        waveforms = await self._preprocess_audio(audios, params["sample_rate"])

        def _embed() -> List[VoiceEmbedding]:
            import numpy as np
            import torch.nn.functional as F
            import torch

            embeddings: List[VoiceEmbedding] = []

            # Infer the model's current dtype from a parameter so inputs match
            # whatever the loader cast the weights to.
            model_dtype = next(self.inference.model.parameters()).dtype

            for waveform, sample_rate in waveforms:
                tensor = torch.from_numpy(waveform).unsqueeze(0).to(model_dtype)

                if self.device is not None:
                    tensor = tensor.to(self.device)

                with torch.no_grad():
                    output = self.inference({ "waveform": tensor, "sample_rate": sample_rate })

                vector = torch.as_tensor(np.asarray(output)).float().flatten()

                if params["normalize"]:
                    vector = F.normalize(vector, p=2, dim=-1, eps=1e-12)

                embeddings.append(VoiceEmbedding(vector.cpu().tolist()))

            return embeddings

        return await self._run_in_executor(_embed)

    async def _preprocess_audio(self, audios: List[MediaSource], sample_rate: Optional[int]) -> List[Tuple[np.ndarray, int]]:
        waveforms: List[Tuple[np.ndarray, int]] = []

        for audio in audios:
            buffer = await AudioBufferStreamer(audio, sample_rate=sample_rate, channel="mono").collect()
            waveforms.append((buffer.waveform, buffer.sample_rate))

        return waveforms

class PyannoteVoiceEmbeddingTaskDriver(ModelTaskDriver):
    config: PyannoteVoiceEmbeddingModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.inference: Optional[Any] = None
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
        self.inference, self.device = await self._load_pretrained_inference()

    async def _unload_model(self) -> None:
        self.inference = None
        self.device = None

    async def _load_pretrained_inference(self) -> Tuple[Any, torch.device]:
        from pyannote.audio import Model, Inference

        model_path = await self._provision_model(self.config.model)
        device = self._resolve_device(self.config.device)

        if self.config.precision is not None:
            dtype = self._resolve_torch_dtype(self.config.precision)
        else:
            dtype = None

        def _load() -> Any:
            token = self._resolve_huggingface_token(self.config.model)
            model = Model.from_pretrained(model_path, token=token)

            if model is None:
                raise RuntimeError(
                    f"Failed to load pyannote embedding model '{model_path}'. "
                    "Verify the HuggingFace token has access to the gated model."
                )

            if dtype is not None:
                model.to(dtype)

            inference = Inference(model, window="whole")
            inference.to(device)

            return inference

        inference = await self._run_in_executor(_load)

        return inference, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await PyannoteVoiceEmbeddingTaskAction(
            self.owner,
            action,
            self,
            self.inference,
            self.device
        ).run(context)
