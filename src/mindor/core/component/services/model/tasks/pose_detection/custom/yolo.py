from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import ModelComponentConfig, ModelPrecision
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, YoloPoseDetectionModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.variable.image import convert_images
from mindor.core.foundation.cancellation import CancellationToken
from ..common import PoseDetectionTaskAction
from ..utils import openpose, coco
from ....base import ComponentActionContext, ModelTaskDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from ultralytics import YOLO
    from ultralytics.engine.results import Results
    import numpy as np
    import torch

class YoloPoseDetectionTaskAction(PoseDetectionTaskAction):
    config: YoloPoseDetectionModelActionConfig
    driver: YoloPoseDetectionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: YoloPoseDetectionModelActionConfig,
        driver: YoloPoseDetectionTaskDriver,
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

            predictions = self.model.predict(
                source=convert_images(images, "RGB"),
                conf=params["min_confidence"],
                max_det=params["max_detection_count"],
                device=self.device,
                half=self.half_precision,
                verbose=False,
            )

            for image, prediction in zip(images, predictions):
                results.append(self._serialize_detection_result(image, prediction, params))

            return results

        return await self._run_in_executor(_detect)

    def _serialize_detection_result(
        self,
        image: PILImage.Image,
        prediction: Results,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        width, height         = image.size
        keypoints_xy          = prediction.keypoints.xy.cpu().numpy()
        keypoints_confidences = prediction.keypoints.conf.cpu().numpy() if prediction.keypoints.conf is not None else None
        boxes_xyxy            = prediction.boxes.xyxy.cpu().numpy()
        boxes_confidences     = prediction.boxes.conf.cpu().numpy()

        poses: List[Dict[str, Any]] = []

        for index in range(keypoints_xy.shape[0]):
            pose: Dict[str, Any] = {}

            keypoints_confidence = keypoints_confidences[index] if keypoints_confidences is not None else None

            if params["return_keypoints"] or params["return_skeleton_image"]:
                keypoints = self._serialize_keypoints(keypoints_xy[index], keypoints_confidence, params["min_presence_confidence"])

                if params["skeleton_format"] == "openpose":
                    keypoints = coco.to_body_18(keypoints)
            else:
                keypoints = None

            pose["bounding_box"] = self._serialize_bounding_box(boxes_xyxy[index], width, height)
            pose["score"] = float(boxes_confidences[index])

            if params["return_image"]:
                pose["image"] = self._crop_pose_image(image, boxes_xyxy[index], params["crop_margin_ratio"])

            if params["return_keypoints"]:
                pose["keypoints"] = keypoints

            if params["return_skeleton_image"]:
                background = params["skeleton_background"]

                if params["skeleton_format"] == "openpose":
                    pose["skeleton_image"] = openpose.render_skeleton(keypoints, width, height, background=background)
                else:
                    pose["skeleton_image"] = coco.render_skeleton(keypoints, width, height, background=background)

            poses.append(pose)

        return {
            "poses":  poses,
            "width":  width,
            "height": height,
        }

    def _serialize_keypoints(
        self,
        keypoints_xy: np.ndarray,
        keypoints_confidence: Optional[np.ndarray],
        min_visibility: float,
    ) -> List[Dict[str, Any]]:
        keypoints: List[Dict[str, Any]] = []

        for keypoint in range(keypoints_xy.shape[0]):
            visibility = float(keypoints_confidence[keypoint]) if keypoints_confidence is not None else 1.0
            x, y = int(keypoints_xy[keypoint, 0]), int(keypoints_xy[keypoint, 1])

            if visibility < min_visibility or (x == 0 and y == 0):
                keypoints.append({ "x": 0, "y": 0, "visibility": 0.0 })
            else:
                keypoints.append({ "x": x, "y": y, "visibility": visibility })

        return keypoints

    def _serialize_bounding_box(self, box_xyxy: np.ndarray, width: int, height: int) -> Dict[str, int]:
        x1, y1, x2, y2 = box_xyxy

        x1 = max(0, int(x1))
        y1 = max(0, int(y1))
        x2 = min(width, int(x2))
        y2 = min(height, int(y2))

        return { "x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1 }

    @staticmethod
    def _crop_pose_image(image: PILImage.Image, box_xyxy: np.ndarray, padding: float) -> Optional[PILImage.Image]:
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

class YoloPoseDetectionTaskDriver(ModelTaskDriver):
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
        return await YoloPoseDetectionTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device,
            bool(self.config.precision == ModelPrecision.FLOAT16)
        ).run(context)
