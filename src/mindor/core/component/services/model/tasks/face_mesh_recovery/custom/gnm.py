from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import GNMFaceMeshRecoveryModelComponentConfig, GNMLandmarkPreset, GNMMeshPreset
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, GNMFaceMeshRecoveryModelActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.iterators import StreamIterator
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import FaceMeshRecoveryTaskAction
from PIL import Image as PILImage

if TYPE_CHECKING:
    import numpy as np

class GNMFaceMeshRecoveryTaskAction(FaceMeshRecoveryTaskAction):
    """Single-image GNM Head reconstruction.

    GNM's two-stage pipeline runs per image: the landmark regressor (GLR)
    predicts 729 dense facial landmarks whose bounding box drives the
    square crop fed to the mesh regressor (GMR). GMR then regresses GNM
    identity, expression, and camera-space pose in a single feed-forward
    pass.
    """
    config: GNMFaceMeshRecoveryModelActionConfig
    driver: GNMFaceMeshRecoveryTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: GNMFaceMeshRecoveryModelActionConfig,
        driver: GNMFaceMeshRecoveryTaskDriver,
        landmark_model: Any,
        gmr_model: Any,
        detector: Any,
    ):
        super().__init__(owner, config, driver)

        self.landmark_model: Any = landmark_model
        self.gmr_model: Any = gmr_model
        self.detector: Any = detector

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        image = await context.render_image(self.config.image)

        is_single_input    = not isinstance(image, (list, StreamIterator, AsyncIterator))
        is_streaming_input = isinstance(image, (StreamIterator, AsyncIterator))

        return (image,), image, is_single_input, is_streaming_input

    async def _recover_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        def _recover() -> List[Dict[str, Any]]:
            return [ self._recover(image, params) for (image,) in inputs ]

        return await self._run_in_executor(_recover)

    def _recover(self, image: PILImage.Image, params: Dict[str, Any]) -> Dict[str, Any]:
        import numpy as np

        width, height = image.size
        image = np.asarray(image.convert("RGB"), dtype=np.uint8)

        # IterativeDetector returns at most one tight face box, or [] when
        # detection fails (collapsed landmarks, out-of-image, NaN sigmas).
        boxes = self.detector.predict_from_image(image)

        if not boxes:
            return { "faces": [], "width": width, "height": height }

        bbox = boxes[0]

        if bbox.confidence < params["min_confidence"]:
            return { "faces": [], "width": width, "height": height }

        landmark_roi = self.landmark_model.roi_from_box(bbox)
        landmark_prediction = self.landmark_model.predict_from_image(image, roi=landmark_roi)

        coordinates = np.asarray(landmark_prediction.image_coordinates[0])
        sigmas = np.asarray(landmark_prediction.image_sigmas[0]) if landmark_prediction.image_sigmas is not None else None

        face = self._serialize_face(image, bbox, coordinates, sigmas, (width, height), params)

        return { "faces": [ face ], "width": width, "height": height }

    def _serialize_face(
        self,
        image: np.ndarray,
        bbox: Any,
        coordinates: np.ndarray,
        sigmas: Optional[np.ndarray],
        image_size: Tuple[int, int],
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        face: Dict[str, Any] = { "confidence": float(bbox.confidence) }

        if params["return_bounding_box"]:
            face["bounding_box"] = self._serialize_bounding_box(bbox)

        if params["return_landmarks"]:
            face["landmarks"] = coordinates.tolist()

        if params["return_landmark_sigmas"]:
            face["landmark_sigmas"] = sigmas.tolist() if sigmas is not None else None

        if params["return_mesh_params"]:
            face["mesh_params"] = self._predict_mesh_params(image, bbox, image_size)

        return face

    def _serialize_bounding_box(self, bbox: Any) -> Dict[str, Any]:
        # BoundingBox subclasses Rectangle; top_left is (x, y), size is (w, h).
        return {
            "x":      int(bbox.left),
            "y":      int(bbox.top),
            "width":  int(bbox.width),
            "height": int(bbox.height),
        }

    def _predict_mesh_params(
        self,
        image: np.ndarray,
        bbox: Any,
        image_size: Tuple[int, int],
    ) -> Dict[str, Any]:
        from gnm.prediction.predictors.core import camera
        import numpy as np

        width, height = image_size

        # `roi_from_box` frames the detector box with GMR's own expansion factor
        # and 252×252 output size — no rescale param to tune here.
        roi = self.gmr_model.roi_from_box(bbox)
        intrinsics = camera.PinholeIntrinsics.from_image_sizes([ (width, height) ])
        prediction = self.gmr_model.predict_from_rois([ image ], [ roi ], camera_to_image=intrinsics.crop([ roi ]))

        return {
            "identity":    np.asarray(prediction.identity[0]).tolist(),
            "expression":  np.asarray(prediction.expression[0]).tolist(),
            "rotations":   np.asarray(prediction.rotations[0]).tolist(),
            "translation": np.asarray(prediction.translation[0]).tolist(),
        }

class GNMFaceMeshRecoveryTaskDriver(ModelTaskDriver):
    config: GNMFaceMeshRecoveryModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.landmark_model: Optional[Any] = None
        self.gmr_model: Optional[Any] = None
        self.detector: Optional[Any] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        # GNM pins Python>=3.12 and ships as a git-only install; the `predict`
        # extra pulls JAX, optax, ai-edge-litert, and the other prediction-time
        # deps. mitsuba is omitted because it's only needed for mesh rendering.
        # Distribution name is `google-gnm`; the installed top-level module is `gnm`.
        return [
            *(super()._get_setup_requirements() or []),
            "google-gnm[predict]@git+https://github.com/google/GNM.git",
            "Pillow>=10.0",
            "numpy>=1.26",
        ]

    async def _load_model(self) -> None:
        self.landmark_model, self.gmr_model, self.detector = await self._load_pipeline()

    async def _unload_model(self) -> None:
        self.landmark_model = None
        self.gmr_model = None
        self.detector = None

    async def _load_pipeline(self) -> Tuple[Any, Any, Any]:
        # GNM.from_remote() mkdirs the cache_dir on first use.
        cache_dir = self.config.model._resolve_model_cache_dir()

        def _load() -> Tuple[Any, Any, Any]:
            from gnm.prediction.models import catalog  # pyright: ignore[reportMissingImports]
            from gnm.prediction.predictors import landmarks  # pyright: ignore[reportMissingImports]
            from gnm.prediction.predictors import gmr  # pyright: ignore[reportMissingImports]
            from gnm.prediction.predictors.detectors import iterative_detector  # pyright: ignore[reportMissingImports]
            from gnm.shape import gnm_numpy  # pyright: ignore[reportMissingImports]

            landmark_model = landmarks.LandmarkModel.from_remote(
                version=gnm_numpy.GNMMajorVersion.V4,
                variant=gnm_numpy.GNMVariant.HEAD,
                preset=_resolve_landmark_preset(catalog, self.config.landmark_preset),
                cache_dir=cache_dir,
            )
            gmr_model = gmr.GMRModel.from_remote(
                version=gnm_numpy.GNMMajorVersion.V4,
                variant=gnm_numpy.GNMVariant.HEAD,
                preset=_resolve_mesh_preset(catalog, self.config.mesh_preset),
                signature="inference_with_camera_to_image",
                cache_dir=cache_dir,
            )
            detector = iterative_detector.IterativeDetector(model=landmark_model)

            return landmark_model, gmr_model, detector

        return await self._run_in_executor(_load)

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await GNMFaceMeshRecoveryTaskAction(
            self.owner,
            action,
            self,
            self.landmark_model,
            self.gmr_model,
            self.detector,
        ).run(context)

def _resolve_landmark_preset(catalog: Any, preset: GNMLandmarkPreset) -> Any:
    if preset == GNMLandmarkPreset.EDGE_XXS:
        return catalog.LandmarkModelPreset.EDGE_XXS

    if preset == GNMLandmarkPreset.VIT_LARGE:
        return catalog.LandmarkModelPreset.VIT_LARGE

    raise ValueError(f"Unknown landmark preset: {preset}")

def _resolve_mesh_preset(catalog: Any, preset: GNMMeshPreset) -> Any:
    if preset == GNMMeshPreset.VIT_LARGE:
        return catalog.GMRModelPreset.VIT_LARGE

    raise ValueError(f"Unknown mesh preset: {preset}")
