from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Optional, Dict, List, Any
from mindor.dsl.schema.action import ModelActionConfig, HuggingfaceImageBackgroundRemovalModelActionConfig
from mindor.dsl.schema.component import HuggingfaceImageBackgroundRemovalModelArchitecture, ModelConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.cancellation import CancellationToken
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import ComponentActionContext, ModelTaskDriver
from ...base.huggingface.multimodal import HuggingfaceMultimodalModelTaskDriver
from .common import ImageBackgroundRemovalTaskAction
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, ProcessorMixin
    import torch

_IMAGENET_MEAN = (0.485, 0.456, 0.406)
_IMAGENET_STD  = (0.229, 0.224, 0.225)

class HuggingfaceImageBackgroundRemovalTaskAction(ImageBackgroundRemovalTaskAction):
    config: HuggingfaceImageBackgroundRemovalModelActionConfig
    driver: HuggingfaceImageBackgroundRemovalTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: HuggingfaceImageBackgroundRemovalModelActionConfig,
        driver: HuggingfaceImageBackgroundRemovalTaskDriver,
        model: PreTrainedModel,
        device: torch.device,
    ):
        super().__init__(owner, config, driver, device)

        self.model: PreTrainedModel = model

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        image_size = await context.render_scalar(self.config.params.image_size, int)

        params["image_size"] = image_size

        return params

    async def _predict_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        def _predict() -> List[PILImage.Image]:
            from torchvision import transforms
            import torch

            transform = transforms.Compose([
                transforms.Resize((params["image_size"], params["image_size"])),
                transforms.ToTensor(),
                transforms.Normalize(_IMAGENET_MEAN, _IMAGENET_STD),
            ])

            batch = torch.stack([ transform(image.convert("RGB")) for image in images ]).to(self.device, dtype=self.model.dtype)

            with torch.inference_mode():
                outputs = self.model(batch)

            logits = outputs[-1] if isinstance(outputs, (list, tuple)) else outputs
            probs = torch.sigmoid(logits).squeeze(1).float().cpu()

            results: List[PILImage.Image] = []

            for prob, image in zip(probs, images):
                mask_tensor = (prob * 255.0).clamp(0, 255).to(torch.uint8)
                mask = PILImage.fromarray(mask_tensor.numpy(), mode="L")

                results.append(self._render_output(image, mask, params["format"]))

            return results

        return await self._run_in_executor(_predict)

@register_model_task_driver(ModelTaskType.IMAGE_BACKGROUND_REMOVAL, ModelDriverType.HUGGINGFACE)
class HuggingfaceImageBackgroundRemovalTaskDriver(HuggingfaceMultimodalModelTaskDriver):
    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision"),
            "transformers",
            "accelerate",
            "timm",
            "kornia",
            "einops",
        ]

    def _get_model_class(self) -> Type[PreTrainedModel]:
        if self.config.architecture == HuggingfaceImageBackgroundRemovalModelArchitecture.AUTO:
            from transformers import AutoModelForImageSegmentation
            return AutoModelForImageSegmentation

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    def _get_model_params(self, model: ModelConfig) -> Dict[str, Any]:
        params = super()._get_model_params(model)

        params["trust_remote_code"] = True

        return params

    def _get_processor_class(self) -> Optional[Type[ProcessorMixin]]:
        return None

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await HuggingfaceImageBackgroundRemovalTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device
        ).run(context)
