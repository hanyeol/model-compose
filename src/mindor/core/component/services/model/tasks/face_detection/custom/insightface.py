from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import ModelComponentConfig, ModelConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, InsightfaceFaceDetectionModelActionConfig
from mindor.core.foundation.package.onnxruntime import get_onnxruntime_distributions
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.logger import logging
from ..common import FaceDetectionTaskAction, FaceEmbedding
from ....base import ComponentActionContext, ModelTaskDriver
from ....utils.onnxruntime import resolve_onnx_providers
from PIL import Image as PILImage
import os, shutil

if TYPE_CHECKING:
    from insightface.app import FaceAnalysis
    from insightface.app.common import Face
    import numpy as np

class InsightfaceFaceDetectionTaskAction(FaceDetectionTaskAction):
    config: InsightfaceFaceDetectionModelActionConfig
    driver: InsightfaceFaceDetectionTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: InsightfaceFaceDetectionModelActionConfig,
        driver: InsightfaceFaceDetectionTaskDriver,
        model: FaceAnalysis,
        ctx_id: int
    ):
        super().__init__(owner, config, driver)

        self.model: FaceAnalysis = model
        self.ctx_id: int = ctx_id

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        return_gender_age    = await context.render_scalar(self.config.return_gender_age, bool)
        normalize_embeddings = await context.render_scalar(self.config.normalize_embeddings, bool)
        detection_size       = await context.render_variable(self.config.params.detection_size)

        if not isinstance(detection_size, (list, tuple)) or len(detection_size) != 2:
            raise ValueError(f"'detection_size' must be a (width, height) pair, got {detection_size!r}")

        params.update({
            "return_gender_age":    return_gender_age,
            "normalize_embeddings": normalize_embeddings,
            "detection_size":       (int(detection_size[0]), int(detection_size[1])),
        })

        return params

    async def _detect_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        def _detect() -> List[Dict[str, Any]]:
            import numpy as np
            import cv2

            # InsightFace treats `min_confidence` as the detector threshold.
            self.driver.prepare_detector(params["detection_size"], params["min_confidence"])

            results: List[Dict[str, Any]] = []

            for image in images:
                bgr_frame = cv2.cvtColor(np.asarray(image.convert("RGB")), cv2.COLOR_RGB2BGR)
                detections = self.model.get(bgr_frame, max_num=params["max_detection_count"])

                results.append(self._serialize_detection_result(image, detections, params))

            return results

        async with self.driver.lock_model():
            return await self._run_in_executor(_detect)

    def _serialize_detection_result(
        self,
        image: PILImage.Image,
        detections: List[Face],
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        width, height = image.size
        faces: List[Dict[str, Any]] = []

        for detection in detections:
            face: Dict[str, Any] = {
                "bounding_box": self._serialize_bounding_box(detection.bbox, width, height),
                "score":        float(getattr(detection, "det_score", 0.0)),
            }

            if params["return_image"]:
                face["image"] = self._crop_face_image(image, detection.bbox, params["crop_margin_ratio"])

            if params["return_embedding"]:
                embedding_attr = "normed_embedding" if params["normalize_embeddings"] else "embedding"
                embedding      = getattr(detection, embedding_attr, None)

                if embedding is not None:
                    face["embedding"] = FaceEmbedding(embedding.tolist())

            if params["return_landmarks"]:
                landmarks = self._serialize_landmarks(detection)

                if landmarks:
                    face["landmarks"] = landmarks

            if params["return_gender_age"]:
                gender = getattr(detection, "gender", None)
                age    = getattr(detection, "age", None)

                if gender is not None:
                    face["gender"] = self._gender_to_label(int(gender))

                if age is not None:
                    face["age"] = int(age)

            faces.append(face)

        return {
            "faces":  faces,
            "width":  width,
            "height": height,
        }

    @staticmethod
    def _serialize_bounding_box(bbox: np.ndarray, width: int, height: int) -> Dict[str, int]:
        x1, y1, x2, y2 = [ int(v) for v in bbox ]

        cx1 = max(0, x1)
        cy1 = max(0, y1)
        cx2 = min(width,  x2)
        cy2 = min(height, y2)

        return { "x": cx1, "y": cy1, "width": cx2 - cx1, "height": cy2 - cy1 }

    @staticmethod
    def _crop_face_image(image: PILImage.Image, bbox: np.ndarray, padding: float) -> Optional[PILImage.Image]:
        """Crop `image` at the detected bounding box grown by `padding` on each
        side (as a ratio of the box's own width/height) before clipping to the
        image bounds. The returned bounding box in the result stays
        detector-raw so downstream area/overlap checks still match the
        detector's output.
        Returns None when the padded box has no valid overlap with the frame
        (fully outside or zero-area)."""
        width, height = image.size
        x1, y1, x2, y2 = [ int(v) for v in bbox ]

        if padding > 0.0:
            w = x2 - x1
            h = y2 - y1
            x1 -= int(w * padding)
            y1 -= int(h * padding)
            x2 += int(w * padding)
            y2 += int(h * padding)

        cx1 = max(0, x1)
        cy1 = max(0, y1)
        cx2 = min(width,  x2)
        cy2 = min(height, y2)

        if cx2 <= cx1 or cy2 <= cy1:
            return None

        return image.crop((cx1, cy1, cx2, cy2))

    @staticmethod
    def _gender_to_label(gender: int) -> str:
        return "male" if gender == 1 else "female"

    def _serialize_landmarks(self, detection: Face) -> List[Dict[str, int]]:
        # Prefer the densest landmark set the loaded model exposes.
        for attr in ("landmark_2d_106", "landmark_3d_68", "kps"):
            points = getattr(detection, attr, None)

            if points is not None:
                return [ { "x": int(point[0]), "y": int(point[1]) } for point in points ]

        return []

class InsightfaceFaceDetectionTaskDriver(ModelTaskDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[FaceAnalysis] = None
        self.ctx_id: int = -1

        self._detection_size: Optional[Tuple[int, int]] = None
        self._detection_threshold: Optional[float] = None

    def prepare_detector(self, detection_size: Tuple[int, int], detection_threshold: float) -> None:
        # On CPU `FaceAnalysis.prepare()` tears down and rebuilds the ONNX
        # sessions, so callers skip no-op calls by comparing against the cached
        # `_detection_*` fields. Must be invoked inside `lock_model()` so
        # a concurrent request cannot observe a half-torn-down session.
        if self._detection_size != detection_size or self._detection_threshold != detection_threshold:
            self.model.prepare(ctx_id=self.ctx_id, det_size=detection_size, det_thresh=detection_threshold)

            self._detection_size = detection_size
            self._detection_threshold = detection_threshold

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            ("onnxruntime", get_onnxruntime_distributions()),
            "insightface",
            "opencv-python",
        ]

    async def _load_model(self) -> None:
        self.model, self.ctx_id = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.ctx_id = -1

        self._detection_size = None
        self._detection_threshold = None

    async def _load_pretrained_model(self) -> Tuple[FaceAnalysis, int]:
        from insightface.app import FaceAnalysis

        root, name = await self._provision_model(self.config.model, prefetch=True)
        device = self._resolve_device(self.config.device, use_torch=False)
        ctx_id = device.index or 0 if device.type == "cuda" else -1

        def _load() -> FaceAnalysis:
            providers = resolve_onnx_providers(device)
            allowed_modules = [ module.value for module in self.config.allowed_modules ] if self.config.allowed_modules else None

            logging.debug(f"InsightFace providers: {providers}, allowed_modules: {allowed_modules}")

            model = FaceAnalysis(name=name, root=root, providers=providers, allowed_modules=allowed_modules)
            model.prepare(ctx_id=ctx_id)

            return model

        model = await self._run_in_executor(_load)

        return model, ctx_id

    async def _provision_model(self, model: ModelConfig, prefetch: bool = False) -> Tuple[str, str]:
        path = await super()._provision_model(model, prefetch=prefetch)

        # `FaceAnalysis(name=X, root=R)` expects the pack at `R/models/X/*.onnx`.
        # Reconcile whatever the generic provisioner produced with that layout:
        #   1. Flatten `path/name/` archive nesting if present.
        #   2. Ensure a `models` directory (or symlink) sits alongside the pack.
        name = os.path.basename(path)
        self._flatten_nested_pack(path, name)

        root = os.path.dirname(path)
        self._ensure_models_dir(root)

        # If the pack already lives under a real `models/` directory (e.g. the
        # user pointed `path` at `.../models/antelopev2`), step one level up so
        # `root` names the parent, not the `models` dir itself.
        if os.path.basename(root) == "models" and not os.path.islink(root):
            root = os.path.dirname(root)

        return (root, name)

    @staticmethod
    def _flatten_nested_pack(path: str, name: str) -> None:
        """Some InsightFace archives (e.g. antelopev2.zip) wrap the model files
        in a top-level directory that matches the pack name, so extraction into
        `path/` yields `path/name/*.onnx` instead of `path/*.onnx`. Move the
        files up one level so the layout matches what `FaceAnalysis` expects."""
        nested = os.path.join(path, name)

        if not os.path.isdir(nested):
            return

        for entry in os.listdir(nested):
            src = os.path.join(nested, entry)
            dst = os.path.join(path, entry)

            if os.path.exists(dst):
                continue

            shutil.move(src, dst)

        if not os.listdir(nested):
            os.rmdir(nested)

    @staticmethod
    def _ensure_models_dir(root: str) -> None:
        """`FaceAnalysis` resolves models under `root/models/`. If the caller's
        `root` doesn't already end in `models`, plant a symlink so both layouts
        work. Recreate the link if it's dangling or points somewhere unexpected
        so re-runs after a failed provisioning don't get stuck."""
        if os.path.basename(root) == "models":
            return

        link_path = os.path.join(root, "models")
        target = os.path.abspath(root)

        if os.path.islink(link_path):
            if os.path.realpath(link_path) == target:
                return

            os.unlink(link_path)
        elif os.path.exists(link_path):
            return

        os.symlink(target, link_path, target_is_directory=True)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await InsightfaceFaceDetectionTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.ctx_id
        ).run(context)
