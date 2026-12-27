from __future__ import annotations
from typing import TYPE_CHECKING

from abc import abstractmethod
from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.action import HuggingfaceObjectDetectionModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.variable.image import convert_images
from mindor.core.foundation.cancellation import CancellationToken
from ....base import ComponentActionContext
from ....base.huggingface.multimodal import HuggingfaceMultimodalModelTaskDriver
from ....utils.device import move_tensors_to_device
from ..common import ObjectDetectionTaskAction
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    from transformers import PreTrainedModel, ProcessorMixin
    from torch import Tensor
    import torch

class HuggingfaceObjectDetectionTaskAction(ObjectDetectionTaskAction):
    config: HuggingfaceObjectDetectionModelActionConfig
    driver: HuggingfaceObjectDetectionBaseDriver

    def __init__(
        self,
        owner: ComponentService,
        config: HuggingfaceObjectDetectionModelActionConfig,
        driver: HuggingfaceObjectDetectionBaseDriver,
        model: PreTrainedModel,
        processor: ProcessorMixin,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.model: PreTrainedModel = model
        self.processor: ProcessorMixin = processor
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        text_threshold = await context.render_scalar(self.config.params.text_threshold, float)

        if not 0.0 <= text_threshold <= 1.0:
            raise ValueError(f"'text_threshold' must be between 0.0 and 1.0, got {text_threshold}")

        params.update({
            "text_threshold": text_threshold,
        })

        return params

    async def _detect_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        def _detect() -> List[Dict[str, Any]]:
            import torch

            images_ = convert_images(images, "RGB")
            text = self._build_label_text(params["labels"], len(images_))

            inputs = self.processor(
                text=text,
                images=images_,
                return_tensors="pt",
                padding=True,
            )
            inputs = move_tensors_to_device(inputs, self.device, self.model.dtype)

            with torch.inference_mode():
                outputs = self.model(**inputs)

            target_sizes = torch.tensor(
                [ (image.height, image.width) for image in images_ ],
                device=self.device,
            )
            predictions = self._post_process(outputs, inputs, text, target_sizes, params)

            return [ self._serialize_detection_result(image, prediction, params) for image, prediction in zip(images_, predictions) ]

        return await self._run_in_executor(_detect)

    @abstractmethod
    def _build_label_text(self, labels: List[str], batch_size: int) -> Any:
        pass

    @abstractmethod
    def _post_process(
        self,
        outputs: Any,
        inputs: Dict[str, Tensor],
        text: Any,
        target_sizes: Tensor,
        params: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        pass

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

class HuggingfaceObjectDetectionBaseDriver(HuggingfaceMultimodalModelTaskDriver):
    def _get_setup_requirements(self) -> List[Union[str, Tuple[str, List[str]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torchvision"),
        ]
