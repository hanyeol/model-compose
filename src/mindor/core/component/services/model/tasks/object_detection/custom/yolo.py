from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import ModelComponentConfig, ModelPrecision
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, YoloObjectDetectionModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.variable.image import convert_images
from mindor.core.foundation.cancellation import CancellationToken
from ..common import ObjectDetectionTaskAction
from ....base import ComponentActionContext, ModelTaskDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from ultralytics import YOLO
    from ultralytics.engine.results import Results
    import numpy as np
    import torch

class YoloObjectDetectionTaskAction(ObjectDetectionTaskAction):
    config: YoloObjectDetectionModelActionConfig
    driver: YoloObjectDetectionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: YoloObjectDetectionModelActionConfig,
        driver: YoloObjectDetectionTaskDriver,
        model: YOLO,
        device: Optional[torch.device],
        half_precision: bool = False
    ):
        super().__init__(owner, config, driver)

        self.model: YOLO = model
        self.device: Optional[torch.device] = device
        self.half_precision: bool = half_precision

    async def _detect_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        def _detect() -> List[Dict[str, Any]]:
            results: List[Dict[str, Any]] = []

            classes = self._resolve_class_filter(params["labels"])

            predictions = self.model.predict(
                source=convert_images(images, "RGB"),
                conf=params["min_confidence"],
                iou=params["iou_threshold"],
                max_det=params["max_detection_count"],
                agnostic_nms=params["agnostic_nms"],
                classes=classes,
                device=self.device,
                half=self.half_precision,
                verbose=False,
            )

            for image, prediction in zip(images, predictions):
                results.append(self._serialize_detection_result(image, prediction, params))

            return results

        return await self._run_in_executor(_detect)

    def _resolve_class_filter(self, labels: Optional[List[str]]) -> Optional[List[int]]:
        if not labels:
            return None

        # Ultralytics exposes model.names as either a dict {id: name} or a list [name, ...]
        if isinstance(self.model.names, dict):
            name_to_id = { name: index for index, name in self.model.names.items() }
        else:
            name_to_id = { name: index for index, name in enumerate(self.model.names) }

        class_ids: List[int] = []

        for label in labels:
            if label not in name_to_id:
                available = sorted(name_to_id.keys())
                raise ValueError(f"Unknown label {label!r}. Available labels: {available}")
            class_ids.append(int(name_to_id[label]))

        return class_ids

    def _serialize_detection_result(
        self,
        image: PILImage.Image,
        prediction: Results,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        width, height = image.size
        objects: List[Dict[str, Any]] = []

        if prediction.boxes is not None and len(prediction.boxes) > 0:
            boxes_xyxy        = prediction.boxes.xyxy.cpu().numpy()
            boxes_cls         = prediction.boxes.cls.cpu().numpy()
            boxes_confidences = prediction.boxes.conf.cpu().numpy()
            names             = prediction.names

            for index in range(boxes_xyxy.shape[0]):
                label_id = int(boxes_cls[index])
                object: Dict[str, Any] = {
                    "label":        names[label_id] if label_id in names else None,
                    "label_id":     label_id,
                    "score":        float(boxes_confidences[index]),
                    "bounding_box": self._serialize_bounding_box(boxes_xyxy[index], width, height),
                }

                if params["return_image"]:
                    object["image"] = self._crop_object_image(image, boxes_xyxy[index], params["crop_margin_ratio"])

                objects.append(object)

        return {
            "objects": objects,
            "width":   width,
            "height":  height,
        }

    def _serialize_bounding_box(self, box_xyxy: np.ndarray, width: int, height: int) -> Dict[str, int]:
        x1, y1, x2, y2 = box_xyxy

        x1 = max(0, int(x1))
        y1 = max(0, int(y1))
        x2 = min(width, int(x2))
        y2 = min(height, int(y2))

        return { "x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1 }

    @staticmethod
    def _crop_object_image(image: PILImage.Image, box_xyxy: np.ndarray, padding: float) -> Optional[PILImage.Image]:
        """Crop `image` at the detected bounding box grown by `padding` on each
        side (as a ratio of the box's own width/height) before clipping to the
        image bounds. The returned bounding box in the result stays
        detector-raw so downstream area/overlap checks still match the
        detector's output.
        Returns None when the padded box has no valid overlap with the frame
        (fully outside or zero-area)."""
        width, height = image.size
        x1, y1, x2, y2 = box_xyxy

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

class YoloObjectDetectionTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[YOLO] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch>=2.5,<2.13", "torchvision"),
            "ultralytics",
        ]

    async def _load_model(self) -> None:
        from ultralytics import YOLO

        model_path = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device)

        def _load() -> YOLO:
            model = YOLO(model_path)
            model.to(device)

            return model

        self.model, self.device = await self._run_in_executor(_load), device

    async def _unload_model(self) -> None:
        self.model = None
        self.device = None

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await YoloObjectDetectionTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device,
            bool(self.config.precision == ModelPrecision.FLOAT16)
        ).run(context)
