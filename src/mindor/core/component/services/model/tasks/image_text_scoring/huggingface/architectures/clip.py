from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Tuple, Type, Optional, List, Any
from mindor.dsl.schema.action import ModelActionConfig, ImageTextScoringModelActionConfig
from mindor.dsl.schema.component import HuggingfaceImageTextScoringModelArchitecture
from .....base import ComponentActionContext
from .....utils.device import move_tensors_to_device
from ..base import HuggingfaceImageTextScoringTaskAction, HuggingfaceImageTextScoringBaseDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from transformers import PreTrainedModel, ProcessorMixin
    from torch import Tensor

class ClipHuggingfaceImageTextScoringTaskAction(HuggingfaceImageTextScoringTaskAction):
    config: ImageTextScoringModelActionConfig
    driver: ClipHuggingfaceImageTextScoringTaskDriver

    def _forward(self, images: List[PILImage.Image], texts: List[str]) -> Tuple[Tensor, Optional[Tensor]]:
        import torch

        # SigLIP's text tower pools the last position and is trained with texts padded to a fixed length,
        # so dynamic padding corrupts the pooled representation and makes scores depend on batch-mate lengths.
        if self.driver.config.architecture == HuggingfaceImageTextScoringModelArchitecture.SIGLIP:
            max_length = self.model.config.text_config.max_position_embeddings
            inputs = self.processor(
                images=images,
                text=texts,
                return_tensors="pt",
                padding="max_length",
                max_length=max_length,
                truncation=True,
            )
        else:
            inputs = self.processor(
                images=images,
                text=texts,
                return_tensors="pt",
                padding=True,
                truncation=True,
            )

        inputs = move_tensors_to_device(inputs, self.device, self.model.dtype)

        with torch.inference_mode():
            outputs = self.model(**inputs)
            logits = getattr(outputs, "logits_per_image", None)
            logit_scale = getattr(self.model, "logit_scale", None)

            if logits is not None and logit_scale is not None:
                cosines = logits / logit_scale.exp()
                return cosines.detach().cpu(), logits.detach().cpu()

            # Fallback: compute cosines from projected features directly.
            image_features = self._as_tensor(self.model.get_image_features(pixel_values=inputs["pixel_values"]))
            text_features = self._as_tensor(self.model.get_text_features(
                input_ids=inputs["input_ids"],
                attention_mask=inputs.get("attention_mask", None),
            ))
            image_features = image_features / image_features.norm(p=2, dim=-1, keepdim=True).clamp(min=1e-12)
            text_features = text_features / text_features.norm(p=2, dim=-1, keepdim=True).clamp(min=1e-12)
            cosines = image_features @ text_features.T

            return cosines.detach().cpu(), None

class ClipHuggingfaceImageTextScoringTaskDriver(HuggingfaceImageTextScoringBaseDriver):
    """CLIP-family driver: dual-encoder cosine-similarity scoring. Covers CLIP and
    SigLIP (same architecture, different training loss)."""

    def _get_model_class(self) -> Type[PreTrainedModel]:
        if self.config.architecture == HuggingfaceImageTextScoringModelArchitecture.CLIP:
            from transformers import CLIPModel
            return CLIPModel

        if self.config.architecture == HuggingfaceImageTextScoringModelArchitecture.SIGLIP:
            from transformers import SiglipModel
            return SiglipModel

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        if self.config.architecture == HuggingfaceImageTextScoringModelArchitecture.CLIP:
            from transformers import CLIPProcessor
            return CLIPProcessor

        if self.config.architecture == HuggingfaceImageTextScoringModelArchitecture.SIGLIP:
            from transformers import SiglipProcessor
            return SiglipProcessor

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await ClipHuggingfaceImageTextScoringTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.processor,
            self.device,
        ).run(context)
