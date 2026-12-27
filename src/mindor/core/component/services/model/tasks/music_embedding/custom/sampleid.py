from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Dict, Optional, List, Any
from mindor.dsl.schema.component import ModelComponentConfig, SampleidMusicEmbeddingModelComponentConfig, ModelPrecision
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, MusicEmbeddingModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.audio import AudioBufferStreamer
from mindor.core.foundation.streaming.media import MediaSource
from ......base import ComponentActionContext
from ....base import ModelTaskDriver
from ..common import MusicEmbedding, MusicEmbeddingTaskAction
import os

if TYPE_CHECKING:
    from sampleid import SampleID
    import numpy as np
    import torch

# sampleid ships a 16 kHz mono encoder; the checkpoint's time-axis pooling
# makes the output shape independent of input duration, so callers should
# pre-chunk with an audio-splitter component if per-segment vectors are needed.
_SAMPLEID_SAMPLE_RATE = 16000

class SampleidMusicEmbeddingTaskAction(MusicEmbeddingTaskAction):
    config: MusicEmbeddingModelActionConfig
    driver: SampleidMusicEmbeddingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: MusicEmbeddingModelActionConfig,
        driver: SampleidMusicEmbeddingTaskDriver,
        model: SampleID,
        device: Optional[torch.device],
    ):
        super().__init__(owner, config, driver)

        self.model: SampleID = model
        self.device: Optional[torch.device] = device

    async def _embed_batch(
        self,
        audios: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[MusicEmbedding]:
        waveforms = await self._preprocess_audio(audios)

        def _embed() -> List[MusicEmbedding]:
            import numpy as np
            import torch
            import torch.nn.functional as F

            # sampleid expects (batch, samples). Waveforms may differ in length
            # across the batch — pad on the right with zeros so we can stack.
            max_len = max(waveform.shape[-1] for waveform in waveforms)
            padded = np.stack([
                np.pad(waveform, (0, max_len - waveform.shape[-1])) if waveform.shape[-1] < max_len else waveform
                for waveform in waveforms
            ])

            # Match whatever dtype the loader cast the weights to.
            model_dtype = next(self.model.parameters()).dtype
            x = torch.from_numpy(padded).to(model_dtype)

            if self.device is not None:
                x = x.to(self.device)

            with torch.inference_mode():
                embeddings = self.model(x, audio=True)  # (B, 1, D)

            embeddings = embeddings.squeeze(1).float()

            if params["normalize"]:
                embeddings = F.normalize(embeddings, p=2, dim=-1, eps=1e-12)

            return [ MusicEmbedding(vector) for vector in embeddings.cpu().tolist() ]

        return await self._run_in_executor(_embed)

    async def _preprocess_audio(self, audios: List[MediaSource]) -> List[np.ndarray]:
        import numpy as np

        waveforms: List[np.ndarray] = []

        for audio in audios:
            buffer = await AudioBufferStreamer(audio, sample_rate=_SAMPLEID_SAMPLE_RATE, channel="mono").collect()
            waveform = np.ascontiguousarray(buffer.waveform, dtype=np.float32)

            waveforms.append(waveform)

        return waveforms

class SampleidMusicEmbeddingTaskDriver(ModelTaskDriver):
    config: SampleidMusicEmbeddingModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[SampleID] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchaudio"),
            "sampleid@git+https://github.com/sony/sampleid.git",
            "soxr",
        ]

    async def _load_model(self) -> None:
        self.model, self.device = await self._load_sampleid()

    async def _unload_model(self) -> None:
        self.model = None
        self.device = None

    async def _load_sampleid(self) -> Tuple[SampleID, torch.device]:
        from sampleid import SampleID

        device = self._resolve_device(self.config.device)

        if self.config.precision is not None:
            dtype = self._resolve_torch_dtype(self.config.precision)
        else:
            dtype = None

        def _load() -> Tuple[SampleID, torch.device]:
            # sampleid.SampleID.load_checkpoint auto-downloads the Zenodo weights
            # when ckpt_path is None. The schema stamps a sentinel name for the
            # discriminator, so we only forward the name as a checkpoint path when
            # it points at an existing local file.
            checkpoint_path = self.config.model.name

            if not checkpoint_path or not os.path.isfile(checkpoint_path):
                checkpoint_path = None

            model = SampleID.load_checkpoint(ckpt_path=checkpoint_path, device=device)

            if dtype is not None:
                model.to(dtype)

            return model, device

        return await self._run_in_executor(_load)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await SampleidMusicEmbeddingTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device,
        ).run(context)
