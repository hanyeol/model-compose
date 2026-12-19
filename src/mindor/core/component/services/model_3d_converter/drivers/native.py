from __future__ import annotations
from typing import TYPE_CHECKING

from typing import List, Optional, Dict, Any, Union, Tuple
from mindor.dsl.schema.component import Model3DConverterComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import Model3DConverterActionConfig
from mindor.dsl.schema.common.model_3d import Model3DFormat, is_point_cloud_model_3d_format
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.model_3d import Model3DStreamResource
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.utils.files import get_temporary_path, get_file_extension
from mindor.core.logger import logging
from ....action.media import MediaInputPathResolver
from ..base import Model3DConverterDriver, Model3DConverterDriverType, register_model_3d_converter_driver
from ..base import ComponentActionContext
from .common import Model3DConverterAction
import asyncio, os

if TYPE_CHECKING:
    import trimesh

class NativeModel3DConverterAction(Model3DConverterAction):
    async def _convert_batch(
        self,
        models: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Model3DStreamResource]:
        return await asyncio.gather(*[
            self._convert(model, params, cancellation_token) for model in models
        ])

    async def _convert(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Model3DStreamResource:
        format = params["format"]
        input_path, spooled = await MediaInputPathResolver().resolve(source, default_format=source.format)
        input_format = source.format or (get_file_extension(input_path) if input_path else None)

        if not input_format:
            raise RuntimeError("Cannot determine 3D model input format.")

        if input_format == format.value:
            logging.debug("3D model already in '%s' format; skipping conversion", format.value)

            return Model3DStreamResource(
                FileStreamResource(input_path, auto_delete=spooled),
                format=format.value,
            )

        output_path = get_temporary_path(format.value)

        input_is_point_cloud  = is_point_cloud_model_3d_format(input_format)
        output_is_point_cloud = is_point_cloud_model_3d_format(format.value)

        if input_is_point_cloud != output_is_point_cloud:
            if spooled:
                try:
                    os.remove(input_path)
                except FileNotFoundError:
                    pass

            raise ValueError(
                f"model-3d-converter cannot cross-convert between point cloud and mesh formats "
                f"('{input_format}' -> '{format.value}'). Mesh ↔ point cloud requires reconstruction "
                f"or sampling, which is out of scope for this converter."
            )

        logging.debug("Converting 3D model from '%s' to '%s' (input=%s)", input_format, format.value, input_path)

        try:
            if input_is_point_cloud:
                await asyncio.to_thread(self._export_point_cloud, input_path, input_format, output_path, format.value)
            else:
                await asyncio.to_thread(self._export_mesh, input_path, input_format, output_path, format.value, params)
        finally:
            if spooled:
                try:
                    os.remove(input_path)
                except FileNotFoundError:
                    pass

        logging.debug("3D model conversion completed: '%s'", output_path)

        return Model3DStreamResource(
            FileStreamResource(output_path, auto_delete=True),
            format=format.value
        )

    def _export_mesh(
        self,
        input_path: str,
        input_format: str,
        output_path: str,
        output_format: str,
        params: Dict[str, Any]
    ) -> None:
        import trimesh

        # cascadio only registers its `step`/`stp` loaders in trimesh when it is
        # imported in-process at least once.
        if input_format in ("step", "stp"):
            import cascadio  # noqa: F401  # pyright: ignore[reportMissingImports]

        if input_format == "ply" and self._is_gaussian_splat_ply(input_path):
            scene_or_mesh = self._load_gaussian_splat_ply(input_path, params["min_opacity"])
        elif input_format == "ifc":
            scene_or_mesh = self._load_ifc(input_path)
        else:
            scene_or_mesh = trimesh.load(
                input_path,
                file_type=input_format,
                force="mesh" if output_format in ( "stl", ) else None,
            )

        export_params: Dict[str, Any] = { "file_type": output_format }

        if output_format == Model3DFormat.GLTF:
            export_params["embed_buffers"] = True

        try:
            scene_or_mesh.export(output_path, **export_params)
        except ValueError as error:
            raise RuntimeError(
                f"trimesh cannot export to format '{output_format}'. "
                f"Supported formats depend on the input mesh type; original error: {error}"
            ) from error

    def _export_point_cloud(
        self,
        input_path: str,
        input_format: str,
        output_path: str,
        output_format: str
    ) -> None:
        """Convert between LAS/LAZ/E57 point cloud formats via an intermediate dict.

        The intermediate dict carries only the common fields that survive every pair
        of {LAS, LAZ, E57}:
        - ``xyz``       (N, 3) float64, required
        - ``rgb``       (N, 3) uint16, optional
        - ``intensity`` (N,)   uint16, optional

        Format-specific attributes are not preserved across the LAS↔E57 boundary:
        LAS classification/GPS time are dropped when writing E57, and E57
        scanner/pose metadata is dropped when writing LAS.
        """
        points = self._read_point_cloud(input_path, input_format)

        logging.debug(
            "Decoded point cloud from '%s' (format=%s): %d points, fields=%s",
            input_path, input_format, len(points["xyz"]), sorted(points.keys()),
        )

        self._write_point_cloud(points, output_path, output_format)

        logging.debug("Encoded point cloud to '%s' (format=%s)", output_path, output_format)

    @staticmethod
    def _load_gaussian_splat_ply(path: str, min_opacity: float) -> trimesh.PointCloud:
        """Load a 3D Gaussian Splatting PLY into a colored `trimesh.PointCloud`.

        Color is reconstructed from SH DC coefficients (SH C0 = 1 / (2 * sqrt(pi)))
        and alpha from the logit `opacity`. Per-splat scale/rotation cannot be carried
        by a GLB point cloud, so this is a visualization-friendly approximation of the
        splat rather than a lossless conversion.
        """
        from plyfile import PlyData
        import numpy as np
        import trimesh

        ply = PlyData.read(path)
        vertex = ply["vertex"]

        xyz = np.column_stack([
            np.asarray(vertex["x"], dtype=np.float32),
            np.asarray(vertex["y"], dtype=np.float32),
            np.asarray(vertex["z"], dtype=np.float32),
        ])
        f_dc = np.column_stack([
            np.asarray(vertex["f_dc_0"], dtype=np.float32),
            np.asarray(vertex["f_dc_1"], dtype=np.float32),
            np.asarray(vertex["f_dc_2"], dtype=np.float32),
        ])
        opacity = np.asarray(vertex["opacity"], dtype=np.float32)

        rgb = np.clip(0.5 + 0.28209479177387814 * f_dc, 0.0, 1.0)
        alpha = 1.0 / (1.0 + np.exp(-opacity))

        if min_opacity > 0.0:
            mask = alpha >= min_opacity
            xyz, rgb, alpha = xyz[mask], rgb[mask], alpha[mask]

        rgba = np.empty((len(xyz), 4), dtype=np.uint8)
        rgba[:, :3] = (rgb * 255.0).astype(np.uint8)
        rgba[:, 3] = (alpha * 255.0).astype(np.uint8)

        return trimesh.PointCloud(vertices=xyz, colors=rgba)

    @staticmethod
    def _is_gaussian_splat_ply(path: str) -> bool:
        """Return True if a PLY file is a 3D Gaussian Splatting file.

        3DGS files store color as SH DC coefficients (`f_dc_0..2`) and opacity as a
        logit, rather than the usual `red/green/blue` properties; trimesh ignores
        these custom fields so we detect them upfront and take a dedicated path.
        """
        with open(path, "rb") as file:
            for _ in range(256):
                line = file.readline()

                if not line:
                    break

                text = line.decode("ascii", errors="replace")

                if "f_dc_0" in text:
                    return True

                if text.startswith("end_header"):
                    break

        return False

    @staticmethod
    def _load_ifc(input_path: str) -> trimesh.Trimesh:
        """Load an IFC file as a single flat tessellated `trimesh.Trimesh`.

        BIM semantics (element classification, property sets, spatial hierarchy)
        are discarded; only the aggregated world-space triangulated geometry
        survives.
        """
        import ifcopenshell
        import ifcopenshell.geom
        import numpy as np
        import trimesh

        settings = ifcopenshell.geom.settings()
        settings.set("use-world-coords", True)

        iterator = ifcopenshell.geom.iterator(settings, ifcopenshell.open(input_path))
        vertex_batches: List[Any] = []
        face_batches: List[Any] = []
        vertex_offset = 0

        if iterator.initialize():
            while True:
                shape = iterator.get()
                vertices = np.asarray(shape.geometry.verts, dtype=np.float64).reshape(-1, 3)
                faces = np.asarray(shape.geometry.faces, dtype=np.int64).reshape(-1, 3) + vertex_offset
                vertex_batches.append(vertices)
                face_batches.append(faces)
                vertex_offset += len(vertices)

                if not iterator.next():
                    break

        if not vertex_batches:
            raise RuntimeError(f"IFC file contains no tessellatable geometry: {input_path}")

        return trimesh.Trimesh(
            vertices=np.vstack(vertex_batches),
            faces=np.vstack(face_batches),
            process=False,
        )

    @staticmethod
    def _read_point_cloud(path: str, format: str) -> Dict[str, Any]:
        import numpy as np

        if format in ("las", "laz"):
            import laspy

            las = laspy.read(path)
            points: Dict[str, Any] = {
                "xyz": np.column_stack([np.asarray(las.x), np.asarray(las.y), np.asarray(las.z)]),
            }
            dimension_names = set(las.point_format.dimension_names)

            if { "red", "green", "blue" }.issubset(dimension_names):
                points["rgb"] = np.column_stack([
                    np.asarray(las.red, dtype=np.uint16),
                    np.asarray(las.green, dtype=np.uint16),
                    np.asarray(las.blue, dtype=np.uint16),
                ])

            if "intensity" in dimension_names:
                points["intensity"] = np.asarray(las.intensity, dtype=np.uint16)

            return points

        if format == "e57":
            import pye57

            xyz_parts: List[Any] = []
            rgb_parts: List[Any] = []
            intensity_parts: List[Any] = []

            with pye57.E57(path) as e57:
                has_rgb = True
                has_intensity = True

                for index in range(e57.scan_count):
                    scan = e57.read_scan(index, ignore_missing_fields=True, colors=True, intensity=True)
                    xyz_parts.append(np.column_stack([
                        scan["cartesianX"],
                        scan["cartesianY"],
                        scan["cartesianZ"],
                    ]))

                    scan_has_rgb = all(key in scan for key in ("colorRed", "colorGreen", "colorBlue"))
                    has_rgb = has_rgb and scan_has_rgb

                    if scan_has_rgb:
                        rgb_parts.append(np.column_stack([
                            scan["colorRed"],
                            scan["colorGreen"],
                            scan["colorBlue"],
                        ]))

                    scan_has_intensity = "intensity" in scan
                    has_intensity = has_intensity and scan_has_intensity

                    if scan_has_intensity:
                        intensity_parts.append(scan["intensity"])

            points = { "xyz": np.vstack(xyz_parts) }

            if has_rgb and rgb_parts:
                points["rgb"] = np.vstack(rgb_parts).astype(np.uint16)

            if has_intensity and intensity_parts:
                points["intensity"] = np.concatenate(intensity_parts).astype(np.uint16)

            return points

        raise RuntimeError(f"Unsupported point cloud input format: {format}")

    @staticmethod
    def _write_point_cloud(points: Dict[str, Any], path: str, format: str) -> None:
        import numpy as np

        xyz = points["xyz"]

        if format in ("las", "laz"):
            import laspy

            # LAS point formats 7 (XYZ+RGB) and 6 (XYZ only) are LAS 1.4 standard
            # and carry an `intensity` field by default.
            point_format_id = 7 if "rgb" in points else 6
            header = laspy.LasHeader(point_format=point_format_id, version="1.4")
            header.offsets = np.min(xyz, axis=0)
            header.scales = np.array([0.001, 0.001, 0.001])
            las = laspy.LasData(header)
            las.x = xyz[:, 0]
            las.y = xyz[:, 1]
            las.z = xyz[:, 2]

            if "rgb" in points:
                las.red = points["rgb"][:, 0]
                las.green = points["rgb"][:, 1]
                las.blue = points["rgb"][:, 2]

            if "intensity" in points:
                las.intensity = points["intensity"]

            # laspy 2.x picks LAS vs LAZ from the output extension.
            las.write(path)

            return

        if format == "e57":
            import pye57

            scan_data: Dict[str, Any] = {
                "cartesianX": xyz[:, 0],
                "cartesianY": xyz[:, 1],
                "cartesianZ": xyz[:, 2],
            }

            if "rgb" in points:
                scan_data["colorRed"]   = points["rgb"][:, 0]
                scan_data["colorGreen"] = points["rgb"][:, 1]
                scan_data["colorBlue"]  = points["rgb"][:, 2]

            if "intensity" in points:
                scan_data["intensity"] = points["intensity"]

            with pye57.E57(path, mode="w") as e57:
                e57.write_scan_raw(scan_data, rot=np.eye(3), trans=np.zeros(3))

            return

        raise RuntimeError(f"Unsupported point cloud output format: {format}")

@register_model_3d_converter_driver(Model3DConverterDriverType.NATIVE)
class NativeModel3DConverterDriver(Model3DConverterDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [
            "trimesh",
            "cascadio",
            "laspy[lazrs]",
            "pye57",
            "ifcopenshell",
            "plyfile",
            "numpy"
        ]

    async def _run(self, action: Model3DConverterActionConfig, context: ComponentActionContext) -> Any:
        return await NativeModel3DConverterAction(
            self.owner,
            action
        ).run(context)
