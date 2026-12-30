from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Tuple, Optional, Dict, List, Any
from collections.abc import AsyncIterator
from mindor.dsl.schema.component import MapAnythingImageTo3DModelComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ModelActionConfig, MapAnythingImageTo3DModelActionConfig, MapAnythingAmpDtype, MapAnythingResizeMode
from mindor.core.foundation.package.torch import torch_requirements
from mindor.core.foundation.package.installer import install_package_from_github, is_package_installed
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.iterators import StreamIterator
from mindor.core.foundation.streaming.model_3d import Model3DStreamResource
from mindor.core.foundation.streaming.image import ImageStreamResource
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.foundation.variable.image import ImageArrayValue
from mindor.core.utils.files import get_temporary_path
from ....base import ComponentActionContext, ModelTaskDriver
from ..common import ImageTo3DTaskAction
from PIL import Image as PILImage

if TYPE_CHECKING:
    import torch

class MapAnythingImageTo3DTaskAction(ImageTo3DTaskAction):
    """Multi-view metric 3D reconstruction with Meta's MapAnything.

    Every request bundles a full image set into a single reconstruction — the
    input array is one rig, not iterated view-by-view. The model regresses
    world-frame pointmaps plus per-view cameras in one forward pass, and we
    fuse the masked per-view points into a single `.ply`.
    """
    config: MapAnythingImageTo3DModelActionConfig
    driver: MapAnythingImageTo3DTaskDriver

    def __init__(
        self,
        owner: ComponentService,
        config: MapAnythingImageTo3DModelActionConfig,
        driver: MapAnythingImageTo3DTaskDriver,
        model: Any,
        device: torch.device
    ):
        super().__init__(owner, config, driver)

        self.model: Any = model
        self.device: torch.device = device

    async def _prepare_input(self, context: ComponentActionContext) -> Tuple[Any, Any, bool, bool]:
        images = await context.render_image_array(self.config.image, single_as_array=True)

        # A single scene arrives as one ImageArrayValue; a batch/stream of scenes
        # arrives as list/AsyncIterator of ImageArrayValues so the base
        # `run()` transpose feeds per-scene tuples into `_generate_batch`.
        is_single_input    = isinstance(images, ImageArrayValue)
        is_streaming_input = isinstance(images, (StreamIterator, AsyncIterator))

        return (images,), images, is_single_input, is_streaming_input

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        params = await super()._resolve_params(context)

        resize_mode                 = await context.render_scalar(self.config.params.resize_mode, str)
        resolution_set              = await context.render_scalar(self.config.params.resolution_set, int)
        size                        = await context.render_scalar(self.config.params.size, int)
        use_amp                     = await context.render_scalar(self.config.params.use_amp, bool)
        amp_dtype                   = await context.render_scalar(self.config.params.amp_dtype, str)
        memory_efficient_inference  = await context.render_scalar(self.config.params.memory_efficient_inference, bool)
        minibatch_size              = await context.render_scalar(self.config.params.minibatch_size, int)
        apply_mask                  = await context.render_scalar(self.config.params.apply_mask, bool)
        mask_edges                  = await context.render_scalar(self.config.params.mask_edges, bool)
        edge_normal_threshold       = await context.render_scalar(self.config.params.edge_normal_threshold, float)
        edge_depth_threshold        = await context.render_scalar(self.config.params.edge_depth_threshold, float)
        apply_confidence_mask       = await context.render_scalar(self.config.params.apply_confidence_mask, bool)
        confidence_percentile       = await context.render_scalar(self.config.params.confidence_percentile, float)
        use_multiview_confidence    = await context.render_scalar(self.config.params.use_multiview_confidence, bool)
        return_points               = await context.render_scalar(self.config.return_points, bool)
        return_cameras              = await context.render_scalar(self.config.return_cameras, bool)
        return_depth                = await context.render_scalar(self.config.return_depth, bool)
        return_confidence           = await context.render_scalar(self.config.return_confidence, bool)

        try:
            resize_mode = MapAnythingResizeMode(resize_mode)
        except ValueError:
            raise ValueError(f"Invalid resize_mode: {resize_mode}")

        try:
            amp_dtype = MapAnythingAmpDtype(amp_dtype)
        except ValueError:
            raise ValueError(f"Invalid amp_dtype: {amp_dtype}")

        if resize_mode != MapAnythingResizeMode.FIXED_MAPPING and size is None:
            raise ValueError(f"`size` is required when resize_mode is '{resize_mode.value}'.")

        if not any((return_points, return_cameras, return_depth, return_confidence)):
            raise ValueError("At least one of 'return_points', 'return_cameras', 'return_depth', or 'return_confidence' must be true.")

        params.update({
            "resize_mode":                resize_mode.value,
            "resolution_set":             resolution_set,
            "size":                       size,
            "use_amp":                    use_amp,
            "amp_dtype":                  amp_dtype.value,
            "memory_efficient_inference": memory_efficient_inference,
            "minibatch_size":             minibatch_size,
            "apply_mask":                 apply_mask,
            "mask_edges":                 mask_edges,
            "edge_normal_threshold":      edge_normal_threshold,
            "edge_depth_threshold":       edge_depth_threshold,
            "apply_confidence_mask":      apply_confidence_mask,
            "confidence_percentile":      confidence_percentile,
            "use_multiview_confidence":   use_multiview_confidence,
            "return_points":              return_points,
            "return_cameras":             return_cameras,
            "return_depth":               return_depth,
            "return_confidence":          return_confidence,
        })

        return params

    async def _generate_batch(
        self,
        inputs: Any,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []

        for (images,) in inputs:
            if cancellation_token is not None and cancellation_token.is_cancelled():
                break

            scene_images = await images.collect()

            def _run(scene_images: List[PILImage.Image] = scene_images) -> Dict[str, Any]:
                return self._render(scene_images, params)

            results.append(await self._run_in_executor(_run))

        return results

    def _render(self, images: List[PILImage.Image], params: Dict[str, Any]) -> Dict[str, Any]:
        from mapanything.utils.image import preprocess_inputs

        if not images:
            raise ValueError("MapAnything requires at least one input image.")

        # `preprocess_inputs` consumes `{"img": PIL.Image}` dicts and handles
        # patch-aligned resize + DINOv2-style normalization in one pass; no need
        # to detour through temp files.
        inputs = [
            { "img": image.convert("RGB") }
            for image in images
        ]

        inputs = preprocess_inputs(
            inputs,
            resize_mode=params["resize_mode"],
            resolution_set=params["resolution_set"],
            size=params["size"],
        )

        predictions = self.model.infer(
            inputs,
            memory_efficient_inference=params["memory_efficient_inference"],
            minibatch_size=params["minibatch_size"],
            use_amp=params["use_amp"],
            amp_dtype=params["amp_dtype"],
            apply_mask=params["apply_mask"],
            mask_edges=params["mask_edges"],
            edge_normal_threshold=params["edge_normal_threshold"],
            edge_depth_threshold=params["edge_depth_threshold"],
            apply_confidence_mask=params["apply_confidence_mask"],
            confidence_percentile=params["confidence_percentile"],
            use_multiview_confidence=params["use_multiview_confidence"],
        )

        return self._build_reconstruction_result(predictions, params)

    def _build_reconstruction_result(self, predictions: List[Dict[str, Any]], params: Dict[str, Any]) -> Dict[str, Any]:
        result: Dict[str, Any] = {}

        if params["return_points"]:
            result["points"] = self._write_fused_point_cloud(predictions)

        if params["return_cameras"]:
            result["cameras"] = self._collect_camera_params(predictions)

        if params["return_depth"]:
            result["depth"] = self._collect_depth_maps(predictions)

        if params["return_confidence"]:
            result["confidence"] = self._collect_confidence_maps(predictions)

        return result

    def _write_fused_point_cloud(self, predictions: List[Dict[str, Any]]) -> Model3DStreamResource:
        import numpy as np
        import trimesh

        vertices_chunks: List[Any] = []
        colors_chunks: List[Any] = []

        for pred in predictions:
            pts3d = pred["pts3d"][0].detach().cpu().numpy()
            mask  = pred["mask"][0].detach().cpu().numpy().squeeze(-1)
            rgb   = pred["img_no_norm"][0].detach().cpu().numpy()

            valid_points = pts3d[mask].reshape(-1, 3)

            if valid_points.size == 0:
                continue

            # `img_no_norm` is denormalized back to the input domain; some
            # norm_type branches leave it in [0, 1] floats, others in [0, 255].
            # Detect at runtime so the colored PLY is correct either way.
            valid_colors = rgb[mask].reshape(-1, 3)

            if valid_colors.max() <= 1.0 + 1e-3:
                valid_colors = valid_colors * 255.0

            valid_colors = np.clip(valid_colors, 0.0, 255.0).astype(np.uint8)

            vertices_chunks.append(valid_points)
            colors_chunks.append(valid_colors)

        if not vertices_chunks:
            raise RuntimeError("MapAnything produced no valid points — all pixels were masked out.")

        vertices = np.concatenate(vertices_chunks, axis=0)
        colors   = np.concatenate(colors_chunks, axis=0)

        output_path = get_temporary_path("ply")
        trimesh.PointCloud(vertices=vertices, colors=colors).export(output_path)

        return Model3DStreamResource(
            FileStreamResource(output_path, auto_delete=True),
            format="ply",
            filename="points.ply",
        )

    def _collect_camera_params(self, predictions: List[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            "convention": "opencv_cam2world",
            "views": [
                {
                    "index":                 index,
                    "intrinsics":            pred["intrinsics"][0].detach().cpu().numpy().tolist(),
                    "camera_pose":           pred["camera_poses"][0].detach().cpu().numpy().tolist(),
                    "cam_trans":             pred["cam_trans"][0].detach().cpu().numpy().tolist(),
                    "cam_quats":             pred["cam_quats"][0].detach().cpu().numpy().tolist(),
                    "metric_scaling_factor": pred["metric_scaling_factor"][0].detach().cpu().item(),
                }
                for index, pred in enumerate(predictions)
            ],
        }

    def _collect_depth_maps(self, predictions: List[Dict[str, Any]]) -> List[ImageStreamResource]:
        return [
            self._write_grayscale_image(
                pred["depth_z"][0].detach().cpu().numpy().squeeze(-1),
                pred["mask"][0].detach().cpu().numpy().squeeze(-1),
                f"depth_{index:04d}.png",
            )
            for index, pred in enumerate(predictions)
        ]

    def _collect_confidence_maps(self, predictions: List[Dict[str, Any]]) -> List[ImageStreamResource]:
        return [
            self._write_grayscale_image(
                pred["conf"][0].detach().cpu().numpy(),
                None,
                f"confidence_{index:04d}.png",
            )
            for index, pred in enumerate(predictions)
        ]

    def _write_grayscale_image(self, scalar_map: Any, mask: Optional[Any], filename: str) -> ImageStreamResource:
        import numpy as np

        visible = scalar_map[mask] if mask is not None else scalar_map

        if visible.size == 0:
            grayscale = np.zeros_like(scalar_map, dtype=np.uint8)
        else:
            lo = visible.min()
            hi = visible.max()

            if hi - lo < 1e-9:
                grayscale = np.zeros_like(scalar_map, dtype=np.uint8)
            else:
                grayscale = ((scalar_map - lo) / (hi - lo) * 255.0).clip(0.0, 255.0).astype(np.uint8)

            if mask is not None:
                grayscale = np.where(mask, grayscale, 0).astype(np.uint8)

        output_path = get_temporary_path("png")
        PILImage.fromarray(grayscale, mode="L").save(output_path, "PNG")

        return ImageStreamResource(
            FileStreamResource(output_path, auto_delete=True),
            format="png",
            filename=filename,
        )

class MapAnythingImageTo3DTaskDriver(ModelTaskDriver):
    config: MapAnythingImageTo3DModelComponentConfig

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

        self.model: Optional[Any] = None
        self.device: Optional[torch.device] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            *(super()._get_setup_requirements() or []),
            *torch_requirements("torch", "torchvision"),
        ]

    async def _setup(self) -> None:
        if not is_package_installed("mapanything", revision="main"):
            # MapAnything ships a full Python package (`pyproject.toml` at the
            # repo root). Install from source so its own pins — uniception,
            # plyfile, pillow-heif, hydra-core, ... — come along in one shot.
            await install_package_from_github(
                "mapanything",
                "https://github.com/facebookresearch/map-anything.git",
                revision="main",
                source_path=".",
            )

    async def _load_model(self) -> None:
        self.model, self.device = await self._load_pretrained_model()

    async def _unload_model(self) -> None:
        self.model = None
        self.device = None

    async def _load_pretrained_model(self) -> Tuple[Any, torch.device]:
        from mapanything.models import MapAnything

        device = self._resolve_device(self.config.device)

        if device.type != "cuda":
            raise RuntimeError(
                f"Component '{self.id}': MapAnything requires a CUDA device, "
                f"but resolved device is '{device.type}'. Set component.device to "
                "'cuda' or a specific 'cuda:N' index."
            )

        # `from_pretrained` accepts a HF repo id or a local snapshot directory;
        # `_provision_model` returns the latter once the snapshot is cached, so
        # the model layer doesn't re-enter the hub on every reload.
        model_path = await self._provision_model(self.config.model, prefetch=True)

        def _load() -> Any:
            model = MapAnything.from_pretrained(model_path)
            return model.to(device).eval()

        model = await self._run_in_executor(_load)

        return model, device

    async def _run(self, action: ModelActionConfig, context: ComponentActionContext) -> Any:
        return await MapAnythingImageTo3DTaskAction(
            self.owner,
            action,
            self,
            self.model,
            self.device,
        ).run(context)
