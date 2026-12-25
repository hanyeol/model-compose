from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Type, Optional, Dict, List, Any
from mindor.dsl.schema.action import ModelActionConfig, HuggingfaceObjectDetectionModelActionConfig
from mindor.dsl.schema.component import HuggingfaceObjectDetectionModelArchitecture
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.variable.image import convert_images
from mindor.core.foundation.cancellation import CancellationToken
from ...base import ModelTaskType, ModelDriverType, register_model_task_driver
from ...base import ComponentActionContext, ModelTaskDriver
from ...base.huggingface.multimodal import HuggingfaceMultimodalModelTaskDriver
from .common import ObjectDetectionTaskAction
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, ProcessorMixin
    from torch import Tensor
    import torch

class HuggingfaceObjectDetectionTaskAction(ObjectDetectionTaskAction):
    config: HuggingfaceObjectDetectionModelActionConfig
    driver: HuggingfaceObjectDetectionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: HuggingfaceObjectDetectionModelActionConfig,
        driver: HuggingfaceObjectDetectionTaskDriver,
        model: PreTrainedModel,
        processor: ProcessorMixin,
        device: torch.device,
    ):
        super().__init__(owner, config, driver)

        self.model: PreTrainedModel = model
        self.processor: ProcessorMixin = processor
        self.device: torch.device = device

    async def _detect_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        def _detect() -> List[Dict[str, Any]]:
            import torch

            images_ = convert_images(images, "RGB")

            # OWLv2/OWLViT take one query list per image. Broadcast the shared
            # label set across the batch; text padding handles the per-image
            # token-count difference internally.
            text_queries = [ params["labels"] ] * len(images_)

            inputs = self.processor(
                text=text_queries,
                images=images_,
                return_tensors="pt",
                padding=True,
            )
            inputs = { key: value.to(self.device) for key, value in inputs.items() }

            with torch.inference_mode():
                outputs = self.model(**inputs)

            # `post_process_grounded_object_detection` rescales boxes from the
            # model's input resolution back to the original image pixel space.
            target_sizes = torch.tensor(
                [ (image.height, image.width) for image in images_ ],
                device=self.device,
            )
            predictions = self.processor.post_process_grounded_object_detection(
                outputs=outputs,
                threshold=params["min_confidence"],
                target_sizes=target_sizes,
                text_labels=text_queries,
            )

            results: List[Dict[str, Any]] = []

            for image, prediction in zip(images_, predictions):
                results.append(self._serialize_detection_result(image, prediction, params))

            return results

        return await self._run_in_executor(_detect)

    def _serialize_detection_result(
        self,
        image: PILImage.Image,
        prediction: Dict[str, Any],
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        from torchvision.ops import batched_nms, nms

        width, height = image.size
        boxes: Tensor = prediction["boxes"].detach().cpu()
        scores: Tensor = prediction["scores"].detach().cpu()
        label_indices: Tensor = prediction["labels"].detach().cpu()

        if boxes.numel() == 0:
            return { "objects": [], "width": width, "height": height }

        if params["agnostic_nms"]:
            keep = nms(boxes, scores, params["iou_threshold"])
        else:
            keep = batched_nms(boxes, scores, label_indices, params["iou_threshold"])

        # NMS returns indices sorted by score descending; slicing keeps the top-K.
        keep = keep[: params["max_detection_count"]]

        objects: List[Dict[str, Any]] = []

        for index in keep.tolist():
            label_id = int(label_indices[index])
            object: Dict[str, Any] = {
                "label":        params["labels"][label_id],
                "label_id":     label_id,
                "score":        float(scores[index]),
                "bounding_box": self._serialize_bounding_box(boxes[index], width, height),
            }

            if params["return_image"]:
                object["image"] = self._crop_object_image(image, boxes[index], params["crop_margin_ratio"])

            objects.append(object)

        return { "objects": objects, "width": width, "height": height }

    def _serialize_bounding_box(self, box_xyxy: Tensor, width: int, height: int) -> Dict[str, int]:
        x1, y1, x2, y2 = [ float(v) for v in box_xyxy.tolist() ]

        x1 = max(0, int(x1))
        y1 = max(0, int(y1))
        x2 = min(width, int(x2))
        y2 = min(height, int(y2))

        return { "x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1 }

    @staticmethod
    def _crop_object_image(image: PILImage.Image, box_xyxy: Tensor, padding: float) -> Optional[PILImage.Image]:
        """Crop `image` at the detected bounding box grown by `padding` on each
        side (as a ratio of the box's own width/height) before clipping to the
        image bounds. The returned bounding box in the result stays
        detector-raw so downstream area/overlap checks still match the
        detector's output.
        Returns None when the padded box has no valid overlap with the frame
        (fully outside or zero-area)."""
        width, height = image.size
        x1, y1, x2, y2 = [ float(v) for v in box_xyxy.tolist() ]

        if padding > 0.0:
            box_w = x2 - x1
            box_h = y2 - y1
            x1 -= box_w * padding
            y1 -= box_h * padding
            x2 += box_w * padding
            y2 += box_h * padding

        cx1 = max(0, int(x1))
        cy1 = max(0, int(y1))
        cx2 = min(width,  int(x2))
        cy2 = min(height, int(y2))

        if cx2 <= cx1 or cy2 <= cy1:
            return None

        return image.crop((cx1, cy1, cx2, cy2))

@register_model_task_driver(ModelTaskType.OBJECT_DETECTION, ModelDriverType.HUGGINGFACE)
class HuggingfaceObjectDetectionTaskDriver(HuggingfaceMultimodalModelTaskDriver):
    def _get_setup_requirements(self) -> List[Union[str, Tuple[str, List[str]]]]:
        return [
            *super()._get_setup_requirements(),
            *torch_requirements("torchvision"),
        ]

    def _get_model_class(self) -> Type[PreTrainedModel]:
        if self.config.architecture == HuggingfaceObjectDetectionModelArchitecture.OWLV2:
            from transformers import Owlv2ForObjectDetection
            return Owlv2ForObjectDetection

        if self.config.architecture == HuggingfaceObjectDetectionModelArchitecture.OWLVIT:
            from transformers import OwlViTForObjectDetection
            return OwlViTForObjectDetection

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    def _get_processor_class(self) -> Type[ProcessorMixin]:
        if self.config.architecture == HuggingfaceObjectDetectionModelArchitecture.OWLV2:
            from transformers import Owlv2Processor
            return Owlv2Processor

        if self.config.architecture == HuggingfaceObjectDetectionModelArchitecture.OWLVIT:
            from transformers import OwlViTProcessor
            return OwlViTProcessor

        raise ValueError(f"Unknown architecture: {self.config.architecture}")

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await HuggingfaceObjectDetectionTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.processor,
            self.device,
        ).run(context)
