from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Optional, Dict, List, Any
from mindor.dsl.schema.action import ModelActionConfig, VideoEmbeddingModelActionConfig
from mindor.dsl.schema.component import HuggingfaceVideoEmbeddingModelArchitecture
from mindor.core.foundation.variable.image import ImageArrayValue
from mindor.core.foundation.cancellation import CancellationToken
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import ComponentActionContext
from ...base.huggingface.multimodal import HuggingfaceMultimodalModelTaskDriver
from ...utils.device import move_tensors_to_device
from .common import VideoEmbedding, VideoEmbeddingTaskAction
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, ProcessorMixin
    from torch import Tensor
    import torch

class HuggingfaceVideoEmbeddingTaskAction(VideoEmbeddingTaskAction):
    config: VideoEmbeddingModelActionConfig
    driver: HuggingfaceVideoEmbeddingTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: VideoEmbeddingModelActionConfig,
        driver: HuggingfaceVideoEmbeddingTaskDriver,
        architecture: HuggingfaceVideoEmbeddingModelArchitecture,
        model: PreTrainedModel,
        processor: ProcessorMixin,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.architecture: HuggingfaceVideoEmbeddingModelArchitecture = architecture
        self.model: PreTrainedModel = model
        self.processor: ProcessorMixin = processor
        self.device: torch.device = device

    async def _embed_batch(
        self,
        frames: List[ImageArrayValue],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[VideoEmbedding]:
        frame_count = self._get_expected_frame_count()
        frames: List[List[PILImage.Image]] = [
            await frames_.sample(frame_count, as_image=True) for frames_ in frames
        ]

        def _embed() -> List[VideoEmbedding]:
            import torch, torch.nn.functional as F

            if self.architecture == HuggingfaceVideoEmbeddingModelArchitecture.XCLIP:
                # Work around an upstream issue in transformers 4.55+ where
                # XCLIPModel.get_video_features() calls the internal MIT
                # without return_dict, then fails to read pooler_output from
                # the returned tuple. Route through forward() instead; dummy
                # text is required but video_embeds is independent of it.
                inputs: Dict[str, Tensor] = self.processor(
                    images=frames,
                    text=[ "" ] * len(frames),
                    return_tensors="pt",
                    padding=True,
                )
                inputs = move_tensors_to_device(inputs, self.device, self.model.dtype)

                with torch.inference_mode():
                    outputs = self.model(**inputs, return_dict=True)

                embeddings = outputs.video_embeds
            else:
                inputs: Dict[str, Tensor] = self.processor(
                    images=frames,
                    return_tensors="pt"
                )
                inputs = move_tensors_to_device(inputs, self.device, self.model.dtype)

                with torch.inference_mode():
                    if hasattr(self.model, "get_video_features"):
                        embeddings = self.model.get_video_features(**inputs)
                    else:
                        embeddings = self._get_video_features(inputs)

            if params["normalize"]:
                embeddings = F.normalize(embeddings, p=2, dim=1, eps=1e-12)

            return [ VideoEmbedding(vector) for vector in embeddings.cpu().tolist() ]

        return await self._run_in_executor(_embed)

    def _get_video_features(self, inputs: Dict[str, Tensor]) -> Tensor:
        outputs = self.model(**inputs, return_dict=True)

        if hasattr(outputs, "video_embeds"):
            return outputs.video_embeds

        if hasattr(outputs, "pooler_output") and outputs.pooler_output is not None:
            return outputs.pooler_output

        if hasattr(outputs, "last_hidden_state"):
            # Pure video encoders (VideoMAE, etc.) return per-token hidden
            # states; collapse to a single vector by mean-pooling.
            return outputs.last_hidden_state.mean(dim=1)

        raise ValueError(f"Model does not expose video embeddings: {type(self.model).__name__}")

    def _get_expected_frame_count(self) -> int:
        # X-CLIP nests num_frames under vision_config; pure video encoders
        # (VideoMAE, etc.) expose it at the top level. Fall back to 8 when
        # neither is set.
        vision_config = getattr(self.model.config, "vision_config", None)
        num_frames = getattr(vision_config, "num_frames", None) if vision_config else None

        if not num_frames:
            num_frames = getattr(self.model.config, "num_frames", None)

        return int(num_frames) if num_frames else 8

@register_model_task_driver(ModelTaskType.VIDEO_EMBEDDING, ModelDriverType.HUGGINGFACE)
class HuggingfaceVideoEmbeddingTaskDriver(HuggingfaceMultimodalModelTaskDriver):
    def _get_model_class(self) -> Type[PreTrainedModel]:
        if self.config.architecture == HuggingfaceVideoEmbeddingModelArchitecture.AUTO:
            from transformers import AutoModel
            return AutoModel

        if self.config.architecture == HuggingfaceVideoEmbeddingModelArchitecture.XCLIP:
            from transformers import XCLIPModel
            return XCLIPModel

        if self.config.architecture == HuggingfaceVideoEmbeddingModelArchitecture.VIDEOMAE:
            from transformers import VideoMAEModel
            return VideoMAEModel

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        if self.config.architecture == HuggingfaceVideoEmbeddingModelArchitecture.AUTO:
            from transformers import AutoProcessor
            return AutoProcessor

        if self.config.architecture == HuggingfaceVideoEmbeddingModelArchitecture.XCLIP:
            from transformers import XCLIPProcessor
            return XCLIPProcessor

        if self.config.architecture == HuggingfaceVideoEmbeddingModelArchitecture.VIDEOMAE:
            from transformers import VideoMAEImageProcessor
            return VideoMAEImageProcessor

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await HuggingfaceVideoEmbeddingTaskAction(
            self.owner,
            action,
            self,
            self.config.architecture,
            self.model,
            self.processor,
            self.device
        ).run(context)
