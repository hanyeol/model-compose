from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from mindor.dsl.schema.component import GemXHumanMeshRecoveryModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, GemXHumanMeshRecoveryModelActionConfig
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.installer import install_package_from_github, is_package_installed
from collections.abc import AsyncIterator
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.iterators import StreamIterator
from mindor.core.foundation.streaming.model_3d import Model3DStreamResource
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.utils.files import get_temporary_path
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import HumanMeshRecoveryTaskAction
from PIL import Image as PILImage
from pathlib import Path

if TYPE_CHECKING:
    import numpy as np
    import torch

class GemXHumanMeshRecoveryTaskAction(HumanMeshRecoveryTaskAction):
    """Single-image SOMA body recovery with GEM-X (NVlabs/GEM-X).

    GEM-X regresses SOMA body parameters from a cropped person patch with a
    DINOv3 ViT-H/16+ backbone and a transformer pose head. Each input image
    is first run through the YOLOX person detector to extract bounding
    boxes, which are converted to the (cx, cy, size) square format the
    predictor expects and fed alongside a max-side focal estimate K.
    """
    config: GemXHumanMeshRecoveryModelActionConfig
    driver: GemXHumanMeshRecoveryTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: GemXHumanMeshRecoveryModelActionConfig,
        driver: GemXHumanMeshRecoveryTaskDriver,
        predictor: Any,
        detector: Any,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.predictor: Any = predictor
        self.detector: Any = detector
        self.device: torch.device = device

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        image = await context.render_image(self.config.image)

        is_single_input    = not isinstance(image, (list, StreamIterator, AsyncIterator))
        is_streaming_input = isinstance(image, (StreamIterator, AsyncIterator))

        return (image,), image, is_single_input, is_streaming_input

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        max_person_count = await context.render_scalar(self.config.max_person_count, int)
        rescale_factor   = await context.render_scalar(self.config.params.rescale_factor, float)

        if max_person_count < 1:
            raise ValueError(f"'max_person_count' must be >= 1, got {max_person_count}")

        if rescale_factor <= 0.0:
            raise ValueError(f"'rescale_factor' must be > 0.0, got {rescale_factor}")

        params.update({
            "max_person_count": max_person_count,
            "rescale_factor":   rescale_factor,
        })

        return params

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
        import torch

        width, height = image.size
        image_rgb = np.array(image.convert("RGB"))
        image_bgr = image_rgb[:, :, ::-1].copy()

        boxes_xyxy, box_scores = self._detect_persons(image_bgr, params)

        if boxes_xyxy.shape[0] == 0:
            return { "people": [], "width": width, "height": height }

        boxes_xys = self._square_crops(boxes_xyxy, params["rescale_factor"])

        # GEM-X's predictor accepts a batched crop per person; pass the same
        # source image once per detected box alongside its bbox. Max-side
        # focal estimate mirrors upstream ``pose_intrinsics``.
        focal = float(max(width, height))
        intrinsics = torch.tensor(
            [ [ focal, 0.0, width / 2 ], [ 0.0, focal, height / 2 ], [ 0.0, 0.0, 1.0 ] ],
            dtype=torch.float32,
        ).to(self.device)

        images_tensor = torch.from_numpy(image_rgb).to(self.device)
        images_batch = images_tensor.unsqueeze(0).expand(boxes_xys.shape[0], -1, -1, -1)
        bboxes_tensor = torch.from_numpy(boxes_xys).to(self.device, dtype=torch.float32)
        intrinsics_batch = intrinsics.unsqueeze(0).expand(boxes_xys.shape[0], -1, -1)

        prediction = self.predictor.predict(images_batch, bboxes_tensor, intrinsics_batch)

        people: List[Dict[str, Any]] = [
            self._serialize_person(prediction, boxes_xyxy, boxes_xys, box_scores, index, params)
            for index in range(boxes_xys.shape[0])
        ]

        return { "people": people, "width": width, "height": height }

    def _detect_persons(self, image_bgr: np.ndarray, params: Dict[str, Any]) -> Tuple[np.ndarray, np.ndarray]:
        import numpy as np

        boxes, scores = self.detector.detect(image_bgr)

        if boxes.shape[0] == 0:
            return np.empty((0, 4), dtype=np.float32), np.empty((0,), dtype=np.float32)

        keep = scores > params["min_confidence"]
        boxes, scores = boxes[keep], scores[keep]

        if boxes.shape[0] == 0:
            return np.empty((0, 4), dtype=np.float32), np.empty((0,), dtype=np.float32)

        order = np.argsort(-scores)[:params["max_person_count"]]

        return boxes[order].astype(np.float32), scores[order].astype(np.float32)

    def _square_crops(self, boxes_xyxy: np.ndarray, enlarge: float) -> np.ndarray:
        # Mirrors gem.common.detectors.tracks.square_crops: 3:4-fit, enlarged.
        import numpy as np

        centers = (boxes_xyxy[:, :2] + boxes_xyxy[:, 2:]) / 2
        widths, heights = (boxes_xyxy[:, 2:] - boxes_xyxy[:, :2]).T
        size = np.maximum(heights, widths / 0.75) * enlarge

        return np.concatenate((centers, size[:, None]), axis=-1).astype(np.float32)

    def _serialize_person(
        self,
        prediction: Any,
        boxes_xyxy: np.ndarray,
        boxes_xys: np.ndarray,
        box_scores: np.ndarray,
        index: int,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        person: Dict[str, Any] = { "score": float(box_scores[index]) }

        x1, y1, x2, y2 = boxes_xyxy[index].tolist()
        person["bounding_box"] = {
            "x":      int(x1),
            "y":      int(y1),
            "width":  int(x2 - x1),
            "height": int(y2 - y1),
        }

        if params["return_metadata"]:
            person["metadata"] = {
                "body_model": "soma",
                "parameters": { key: value[index].cpu().numpy().tolist() for key, value in prediction.parameters.items() },
            }

        if params["return_joints_3d"]:
            person["joints_3d"] = prediction.joints_camera[index].cpu().numpy().tolist()

        if params["return_joints_2d"]:
            person["joints_2d"] = prediction.keypoints_2d[index].cpu().numpy().tolist()

        if params["return_vertices"]:
            person["vertices"] = prediction.vertices_camera[index].cpu().numpy().tolist()

        if params["return_mesh"]:
            person["mesh"] = self._export_mesh(prediction, index)

        if params["return_camera"]:
            cx, cy, size = boxes_xys[index].tolist()
            person["camera"] = {
                "translation":     prediction.camera_translation[index].cpu().numpy().tolist(),
                "principal_point": [ cx, cy ],
                "crop_size":       size,
            }

        return person

    def _export_mesh(self, prediction: Any, index: int) -> Model3DStreamResource:
        import numpy as np
        import trimesh

        vertices = prediction.vertices_camera[index].cpu().numpy()
        faces = prediction.faces.cpu().numpy()

        mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)

        # GEM-X predicts vertices in camera axes (+Y down, +Z forward); rotate
        # 180° around X to match glTF's +Y-up convention so viewers show the
        # subject upright.
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.radians(180), [ 1, 0, 0 ]))

        output_path = get_temporary_path("glb")
        mesh.export(output_path, file_type="glb")

        return Model3DStreamResource(
            FileStreamResource(output_path, auto_delete=True),
            format="glb",
            filename="mesh.glb",
        )

class GemXHumanMeshRecoveryTaskDriver(ModelTaskDriver):
    config: GemXHumanMeshRecoveryModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.predictor: Optional[Any] = None
        self.detector: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            # GEM-X pins torch>=2.10,<3 in setup.cfg.
            *torch_requirements("torch>=2.10,<3"),
            "transformers==5.3.0",
            "py-soma-x==0.3.3",
            "numpy>=1.26,<3",
            "scipy>=1.11,<2",
            "einops>=0.8,<1",
            "pillow>=10,<13",
            "opencv-python-headless>=4.10,<5",
            "omegaconf>=2.3,<2.4",
            "onnxruntime>=1.20,<2",
            "trimesh>=4.0",
        ]

    async def _setup(self) -> None:
        if not is_package_installed("gem"):
            # Upstream ships `gem` only as a GitHub source tree; no PyPI release.
            await install_package_from_github(
                "gem",
                "https://github.com/NVlabs/GEM-X.git",
                source_path=".",
            )

    async def _load_model(self) -> None:
        self.predictor, self.detector, self.device = await self._load_pipeline()

    async def _unload_model(self) -> None:
        self.predictor = None
        self.detector = None
        self.device = None

    async def _load_pipeline(self) -> Tuple[Any, Any, torch.device]:
        from gem.pose.api import load_pose_predictor, body_config, checkpoint_pose_release
        from gem.common.detectors import YOLOXONNX

        device = self._resolve_device(self.config.device)

        # GEM-X's ViT-H backbone and ONNX person detector both need CUDA for
        # any practical throughput; fail loudly here rather than stall mid-run.
        if device.type != "cuda":
            raise RuntimeError(
                f"Component '{self.id}': GEM-X requires a CUDA device, "
                f"but resolved device is '{device.type}'. Set component.device to "
                "'cuda' or a specific 'cuda:N' index."
            )

        model_path = await self._provision_model(self.config.model, prefetch=True)
        soma_path = await self._provision_model(self.config.soma.model, prefetch=True)
        detector_path = await self._provision_model(self.config.person_detector.model, prefetch=True)

        checkpoint_path = self._find_file(model_path, "body_s240000.ckpt", required=True)
        detector_onnx_path = self._find_file(detector_path, "*.onnx", required=True)

        def _load() -> Tuple[Any, Any]:
            release = checkpoint_pose_release(checkpoint_path) or body_config()
            predictor = load_pose_predictor(
                checkpoint_path,
                release,
                soma_assets=soma_path,
                device=str(device),
            )

            detector = YOLOXONNX(detector_onnx_path, device=str(device))

            return predictor, detector

        predictor, detector = await self._run_in_executor(_load)

        return predictor, detector, device

    def _find_file(self, root: str, pattern: str, required: bool = False) -> Optional[str]:
        matches = sorted(Path(root).rglob(pattern))

        if not matches:
            if required:
                raise FileNotFoundError(f"No file matching '{pattern}' under '{root}'.")
            return None

        return str(matches[0])

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await GemXHumanMeshRecoveryTaskAction(
            self.owner,
            action,
            self,
            self.predictor,
            self.detector,
            self.device,
        ).run(context)
