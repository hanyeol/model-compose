from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import ModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, YoloFaceDetectionModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.variable.image import convert_images
from mindor.core.foundation.cancellation import CancellationToken
from ..common import FaceDetectionTaskAction
from ....base import ComponentActionContext, ModelTaskDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    import torch
    from ultralytics import YOLO

class YoloFaceDetectionTaskAction(FaceDetectionTaskAction):
    config: YoloFaceDetectionModelActionConfig
    driver: YoloFaceDetectionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: YoloFaceDetectionModelActionConfig,
        driver: YoloFaceDetectionTaskDriver,
        model: YOLO,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.model: YOLO = model
        self.device: torch.device = device

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        detection_size = await context.render_scalar(self.config.params.detection_size, int)
        iou_threshold  = await context.render_scalar(self.config.params.iou_threshold, float)

        if detection_size <= 0:
            raise ValueError(f"'detection_size' must be > 0, got {detection_size}")

        if not 0.0 <= iou_threshold <= 1.0:
            raise ValueError(f"'iou_threshold' must be between 0.0 and 1.0, got {iou_threshold}")

        params.update({
            "detection_size": detection_size,
            "iou_threshold":  iou_threshold,
        })

        return params

    async def _detect_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        def _detect() -> List[Dict[str, Any]]:
            # YOLO's `max_det` is a hard upper bound and treats 0 as "return 0 boxes";
            # fall back to YOLO's own default cap (300) to keep `max_detection_count=0`
            # meaning "unbounded" consistent with the InsightFace driver.
            max_detection_count = params["max_detection_count"] or 300

            predictions = self.model.predict(
                source=convert_images(images, "RGB"),
                imgsz=params["detection_size"],
                conf=params["min_confidence"],
                iou=params["iou_threshold"],
                max_det=max_detection_count,
                device=str(self.device),
                verbose=False,
            )

            results: List[Dict[str, Any]] = []

            for image, prediction in zip(images, predictions):
                results.append(self._serialize_detection_result(image, prediction, params))

            return results

        return await self._run_in_executor(_detect)

    def _serialize_detection_result(
        self,
        image: PILImage.Image,
        prediction: Any,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        width, height = image.size
        faces: List[Dict[str, Any]] = []

        boxes = prediction.boxes

        if boxes is not None and len(boxes) > 0:
            xyxy = boxes.xyxy.cpu().tolist()
            scores = boxes.conf.cpu().tolist()

            for (x1, y1, x2, y2), score in zip(xyxy, scores):
                face: Dict[str, Any] = {
                    "bounding_box": self._serialize_bounding_box(x1, y1, x2, y2, width, height),
                    "score":        float(score),
                }

                if params["return_image"]:
                    face["image"] = self._crop_face_image(image, (x1, y1, x2, y2), params["crop_margin_ratio"])

                faces.append(face)

        return {
            "faces":  faces,
            "width":  width,
            "height": height,
        }

    @staticmethod
    def _serialize_bounding_box(x1: float, y1: float, x2: float, y2: float, width: int, height: int) -> Dict[str, int]:
        cx1 = max(0, int(x1))
        cy1 = max(0, int(y1))
        cx2 = min(width,  int(x2))
        cy2 = min(height, int(y2))

        return { "x": cx1, "y": cy1, "width": cx2 - cx1, "height": cy2 - cy1 }

    @staticmethod
    def _crop_face_image(
        image: PILImage.Image,
        bounding_box: Tuple[float, float, float, float],
        padding: float,
    ) -> Optional[PILImage.Image]:
        """Crop `image` at the detected bounding box grown by `padding` on each
        side (as a ratio of the box's own width/height) before clipping to the
        image bounds. `bounding_box` is the detector-raw `(x1, y1, x2, y2)` in
        the frame's coordinate system; the returned bounding box in the result
        stays detector-raw so downstream area/overlap checks still match the
        detector's output.
        Returns None when the padded box has no valid overlap with the frame
        (fully outside or zero-area)."""
        width, height = image.size
        x1, y1, x2, y2 = bounding_box

        if padding > 0.0:
            w = x2 - x1
            h = y2 - y1
            x1 -= w * padding
            y1 -= h * padding
            x2 += w * padding
            y2 += h * padding

        cx1 = max(0, int(x1))
        cy1 = max(0, int(y1))
        cx2 = min(width,  int(x2))
        cy2 = min(height, int(y2))

        if cx2 <= cx1 or cy2 <= cy1:
            return None

        return image.crop((cx1, cy1, cx2, cy2))

class YoloFaceDetectionTaskDriver(ModelTaskDriver):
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
        self.device = self._resolve_device(self.config.device)

        def _load() -> YOLO:
            model = YOLO(model_path)
            model.to(self.device)

            return model

        self.model = await self._run_in_executor(_load)

    async def _unload_model(self) -> None:
        self.model = None
        self.device = None

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await YoloFaceDetectionTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device
        ).run(context)
