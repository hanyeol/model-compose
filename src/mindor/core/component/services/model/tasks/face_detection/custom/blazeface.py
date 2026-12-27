from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import ModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, BlazeFaceFaceDetectionModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from ..common import FaceDetectionTaskAction
from ....base import ComponentActionContext, ModelTaskDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mediapipe.tasks.python.vision import FaceDetectorResult
    from mediapipe.tasks.python.components.containers import NormalizedKeypoint

class BlazeFaceFaceDetectionTaskAction(FaceDetectionTaskAction):
    config: BlazeFaceFaceDetectionModelActionConfig
    driver: BlazeFaceFaceDetectionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: BlazeFaceFaceDetectionModelActionConfig,
        driver: BlazeFaceFaceDetectionTaskDriver,
        model_path: str
    ):
        super().__init__(owner, config, driver)

        self.model_path: str = model_path

    async def _detect_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        def _detect() -> List[Dict[str, Any]]:
            from mediapipe import Image as MPImage, ImageFormat
            from mediapipe.tasks.python import vision
            from mediapipe.tasks.python.core.base_options import BaseOptions
            import numpy as np

            options = vision.FaceDetectorOptions(
                base_options=BaseOptions(model_asset_path=self.model_path),
                min_detection_confidence=params["min_confidence"],
            )

            results: List[Dict[str, Any]] = []

            with vision.FaceDetector.create_from_options(options) as detector:
                for image in images:
                    rgb_frame = np.asarray(image.convert("RGB"))
                    height, width = rgb_frame.shape[:2]

                    prediction = detector.detect(MPImage(image_format=ImageFormat.SRGB, data=rgb_frame))

                    results.append(self._serialize_detection_result(image, prediction, params))

            return results

        return await self._run_in_executor(_detect)

    def _serialize_detection_result(
        self,
        image: PILImage.Image,
        prediction: FaceDetectorResult,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        width, height = image.size
        faces: List[Dict[str, Any]] = []

        for detection in prediction.detections:
            face: Dict[str, Any] = {
                "bounding_box": self._serialize_bounding_box(detection.bounding_box, width, height),
                "score":        float(detection.categories[0].score) if detection.categories else 0.0,
            }

            if params["return_image"]:
                face["image"] = self._crop_face_image(image, detection.bounding_box, params["crop_margin_ratio"])

            if params["return_landmarks"] and detection.keypoints:
                face["landmarks"] = self._serialize_landmarks(detection.keypoints, width, height)

            faces.append(face)

        return {
            "faces":  faces,
            "width":  width,
            "height": height,
        }

    @staticmethod
    def _serialize_bounding_box(box: Any, width: int, height: int) -> Dict[str, int]:
        x1 = max(0, int(box.origin_x))
        y1 = max(0, int(box.origin_y))
        x2 = min(width,  int(box.origin_x) + int(box.width))
        y2 = min(height, int(box.origin_y) + int(box.height))

        return { "x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1 }

    @staticmethod
    def _crop_face_image(image: PILImage.Image, box: Any, padding: float) -> Optional[PILImage.Image]:
        """Crop `image` at the detected bounding box grown by `padding` on each
        side (as a ratio of the box's own width/height) before clipping to the
        image bounds. The returned bounding box in the result stays
        detector-raw so downstream area/overlap checks still match the
        detector's output.
        Returns None when the padded box has no valid overlap with the frame
        (fully outside or zero-area)."""
        width, height = image.size
        x = int(box.origin_x)
        y = int(box.origin_y)
        w = int(box.width)
        h = int(box.height)

        if padding > 0.0:
            x -= int(w * padding)
            y -= int(h * padding)
            w += int(w * padding * 2)
            h += int(h * padding * 2)

        cx1 = max(0, x)
        cy1 = max(0, y)
        cx2 = min(width,  x + w)
        cy2 = min(height, y + h)

        if cx2 <= cx1 or cy2 <= cy1:
            return None

        return image.crop((cx1, cy1, cx2, cy2))

    def _serialize_landmarks(self, keypoints: List[NormalizedKeypoint], width: int, height: int) -> List[Dict[str, int]]:
        landmarks: List[Dict[str, int]] = []

        for keypoint in keypoints:
            landmarks.append({ "x": int(keypoint.x * width), "y": int(keypoint.y * height) })

        return landmarks

class BlazeFaceFaceDetectionTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model_path: Optional[str] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            "mediapipe"
        ]

    async def _load_model(self) -> None:
        self.model_path = await self._provision_model(self.config.model, prefetch=True)

    async def _unload_model(self) -> None:
        self.model_path = None

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await BlazeFaceFaceDetectionTaskAction(
            self.owner,
            action,
            self,
            self.model_path
        ).run(context)
