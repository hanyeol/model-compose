from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import ModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, BlazePosePoseDetectionModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from ..common import PoseDetectionTaskAction
from ..utils import openpose, blazepose, topology
from ....base import ComponentActionContext, ModelTaskDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mediapipe.tasks.python.vision import PoseLandmarkerResult
    from mediapipe.tasks.python.components.containers import NormalizedLandmark
    from mediapipe import Image as MPImage

class BlazePosePoseDetectionTaskAction(PoseDetectionTaskAction):
    config: BlazePosePoseDetectionModelActionConfig
    driver: BlazePosePoseDetectionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: BlazePosePoseDetectionModelActionConfig,
        driver: BlazePosePoseDetectionTaskDriver,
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
            import numpy as np
            from mediapipe import Image as MPImage, ImageFormat
            from mediapipe.tasks.python import vision
            from mediapipe.tasks.python.core.base_options import BaseOptions

            options = vision.PoseLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=self.model_path),
                running_mode=vision.RunningMode.IMAGE,
                num_poses=params["max_detection_count"],
                min_pose_detection_confidence=params["min_confidence"],
                min_pose_presence_confidence=params["min_presence_confidence"],
                min_tracking_confidence=params["min_tracking_confidence"],
                output_segmentation_masks=params["return_segmentation_mask"],
            )

            results: List[Dict[str, Any]] = []

            with vision.PoseLandmarker.create_from_options(options) as landmarker:
                for image in images:
                    rgb_frame = np.asarray(image.convert("RGB"))
                    height, width = rgb_frame.shape[:2]

                    prediction = landmarker.detect(MPImage(image_format=ImageFormat.SRGB, data=rgb_frame))
                    results.append(self._serialize_detection_result(prediction, width, height, params))

            return results

        return await self._run_in_executor(_detect)

    def _serialize_detection_result(
        self,
        prediction: PoseLandmarkerResult,
        width: int,
        height: int,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        # MediaPipe internal field names (pose_landmarks/pose_world_landmarks) stay inside this method.
        # Outward keys are normalized to keypoints / keypoints_3d.
        landmarks_lists    = prediction.pose_landmarks or []
        landmarks_3d_lists = prediction.pose_world_landmarks or []
        segmentation_masks = prediction.segmentation_masks or []

        poses: List[Dict[str, Any]] = []

        for index, landmarks in enumerate(landmarks_lists):
            pose: Dict[str, Any] = {}

            keypoints = self._serialize_keypoints(landmarks, width, height, params["min_presence_confidence"])
            bounding_box = topology.keypoints_to_bounding_box(keypoints)
            pose["bounding_box"] = self._serialize_bounding_box(bounding_box, width, height, params["crop_margin_ratio"])

            if params["skeleton_format"] == "openpose":
                keypoints = blazepose.to_body_18(keypoints)

            if params["return_keypoints"]:
                pose["keypoints"] = keypoints

            if params["return_keypoints_3d"]:
                pose["keypoints_3d"] = self._serialize_keypoints_3d(landmarks_3d_lists[index])

            if params["return_segmentation_mask"]:
                pose["segmentation_mask"] = self._to_pil_image(segmentation_masks[index])

            if params["return_skeleton_image"]:
                background = params["skeleton_background"]

                if params["skeleton_format"] == "openpose":
                    pose["skeleton_image"] = openpose.render_skeleton(keypoints, width, height, background=background)
                else:
                    pose["skeleton_image"] = blazepose.render_skeleton(keypoints, width, height, background=background)

            poses.append(pose)

        return {
            "poses":  poses,
            "width":  width,
            "height": height,
        }

    @staticmethod
    def _serialize_bounding_box(box: Optional[Dict[str, int]], width: int, height: int, padding: float) -> Optional[Dict[str, int]]:
        if box is None:
            return None

        x, y, w, h = box["x"], box["y"], box["width"], box["height"]

        if padding > 0.0:
            x -= int(w * padding)
            y -= int(h * padding)
            w += int(w * padding * 2)
            h += int(h * padding * 2)

        x1 = max(0, x)
        y1 = max(0, y)
        x2 = min(width, x + w)
        y2 = min(height, y + h)

        return { "x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1 }

    def _serialize_keypoints(self, landmarks: List[NormalizedLandmark], width: int, height: int, min_visibility: float) -> List[Dict[str, Any]]:
        keypoints: List[Dict[str, Any]] = []

        for landmark in landmarks:
            visibility = float(landmark.visibility)
            presence   = float(landmark.presence)
            hidden = visibility < min_visibility or presence < min_visibility
            keypoints.append({
                "x":          0 if hidden else int(landmark.x * width),
                "y":          0 if hidden else int(landmark.y * height),
                "z":          float(landmark.z),
                "visibility": 0.0 if hidden else visibility,
                "presence":   presence,
            })

        return keypoints

    def _serialize_keypoints_3d(self, landmarks: List[NormalizedLandmark]) -> List[Dict[str, Any]]:
        return [
            {
                "x":          float(landmark.x),
                "y":          float(landmark.y),
                "z":          float(landmark.z),
                "visibility": float(landmark.visibility),
                "presence":   float(landmark.presence),
            }
            for landmark in landmarks
        ]

    def _to_pil_image(self, image: MPImage) -> PILImage.Image:
        import numpy as np

        # MediaPipe returns either H×W or H×W×1 depending on version; collapse to 2D.
        array = np.squeeze(image.numpy_view())  # float32 [0, 1]
        return PILImage.fromarray((array * 255).astype(np.uint8), mode="L")

class BlazePosePoseDetectionTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model_path: Optional[str] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "mediapipe" ]

    async def _load_model(self) -> None:
        self.model_path = await self._provision_model(self.config.model, prefetch=True)

    async def _unload_model(self) -> None:
        self.model_path = None

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await BlazePosePoseDetectionTaskAction(
            self.owner,
            action,
            self,
            self.model_path
        ).run(context)
