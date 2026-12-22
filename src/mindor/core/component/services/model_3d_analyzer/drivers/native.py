from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, List, Dict, Any, Union, Tuple
from mindor.dsl.schema.component import Model3DAnalyzerComponentConfig, Model3DAnalyzerDriverType
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import Model3DAnalyzerActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.utils.files import get_file_extension
from ....action.media import MediaInputPathResolver
from ..base import Model3DAnalyzerDriver, register_model_3d_analyzer_driver
from ..base import ComponentActionContext
from .common import Model3DAnalyzerAction
import os

if TYPE_CHECKING:
    import trimesh

class NativeModel3DAnalyzerAction(Model3DAnalyzerAction):
    async def _analyze_mass_center(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_mass_center() -> Dict[str, Any]:
                import trimesh

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)

                min_bound = [ float(x) for x in geometry.bounds[0] ]
                max_bound = [ float(x) for x in geometry.bounds[1] ]

                if isinstance(geometry, trimesh.PointCloud):
                    center = geometry.vertices.mean(axis=0)
                    method = "vertex-mean"
                    is_watertight = None
                    volume = None
                elif geometry.is_watertight:
                    # Volumetric center of mass under uniform density — requires a
                    # closed, winding-consistent mesh to integrate over the interior.
                    center = geometry.center_mass
                    method = "volumetric"
                    is_watertight = True
                    volume = float(geometry.volume)
                else:
                    # Area-weighted centroid of the surface triangles; safe for open
                    # meshes but biased by face density.
                    center = geometry.centroid
                    method = "area-weighted-centroid"
                    is_watertight = False
                    volume = None

                return {
                    "mass_center":   [ float(x) for x in center ],
                    "method":        method,
                    "is_watertight": is_watertight,
                    "volume":        volume,
                    "bounds":        [ min_bound, max_bound ],
                    "vertex_count":  int(len(geometry.vertices)),
                }

            return await self._run_in_executor(_analyze_mass_center)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_bounds(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_bounds() -> Dict[str, Any]:
                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)

                bounds = geometry.bounds
                extents = bounds[1] - bounds[0]
                center = (bounds[0] + bounds[1]) / 2.0
                diagonal = float((extents ** 2).sum() ** 0.5)

                return {
                    "min":          [ float(x) for x in bounds[0] ],
                    "max":          [ float(x) for x in bounds[1] ],
                    "center":       [ float(x) for x in center ],
                    "extents":      [ float(x) for x in extents ],
                    "diagonal":     diagonal,
                    "vertex_count": int(len(geometry.vertices)),
                }

            return await self._run_in_executor(_analyze_bounds)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_volume(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_volume() -> Dict[str, Any]:
                import trimesh

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)

                if isinstance(geometry, trimesh.PointCloud):
                    raise ValueError("Volume is undefined for point cloud inputs; provide a mesh.")

                is_watertight = bool(geometry.is_watertight)
                is_winding_consistent = bool(geometry.is_winding_consistent)

                # `is_volume` is trimesh's stricter gate: watertight AND
                # winding-consistent AND positive volume. Only then is
                # `mesh.volume` physically meaningful.
                is_volume = bool(geometry.is_volume)

                try:
                    convex_hull_volume: Optional[float] = float(geometry.convex_hull.volume)
                except Exception:
                    convex_hull_volume = None

                return {
                    "volume":                float(geometry.volume) if is_volume else None,
                    "signed_volume":         float(geometry.volume),
                    "is_watertight":         is_watertight,
                    "is_winding_consistent": is_winding_consistent,
                    "is_volume":             is_volume,
                    "convex_hull_volume":    convex_hull_volume,
                }

            return await self._run_in_executor(_analyze_volume)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_surface_area(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_surface_area() -> Dict[str, Any]:
                import trimesh

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)

                if isinstance(geometry, trimesh.PointCloud):
                    raise ValueError("Surface area is undefined for point cloud inputs; provide a mesh.")

                return {
                    "area":       float(geometry.area),
                    "face_count": int(len(geometry.faces)),
                }

            return await self._run_in_executor(_analyze_surface_area)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_topology(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_topology() -> Dict[str, Any]:
                import trimesh

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)

                if isinstance(geometry, trimesh.PointCloud):
                    raise ValueError("Topology metrics are undefined for point cloud inputs; provide a mesh.")

                is_watertight = bool(geometry.is_watertight)
                is_winding_consistent = bool(geometry.is_winding_consistent)
                euler_number = int(geometry.euler_number)
                body_count = int(geometry.body_count)

                # Genus is only well-defined for a closed, orientable (winding-
                # consistent) manifold with a single connected component;
                # otherwise `g = (2 - X) / 2` conflates handles with extra
                # components or boundaries.
                genus: Optional[int] = None

                if is_watertight and is_winding_consistent and body_count == 1:
                    genus = (2 - euler_number) // 2

                return {
                    "vertex_count":          int(len(geometry.vertices)),
                    "edge_count":            int(len(geometry.edges)),
                    "face_count":            int(len(geometry.faces)),
                    "is_watertight":         is_watertight,
                    "is_winding_consistent": is_winding_consistent,
                    "euler_number":          euler_number,
                    "body_count":            body_count,
                    "genus":                 genus,
                }

            return await self._run_in_executor(_analyze_topology)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_connected_components(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_connected_components() -> Dict[str, Any]:
                import trimesh

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)

                if isinstance(geometry, trimesh.PointCloud):
                    raise ValueError("Connected components are undefined for point cloud inputs; provide a mesh.")

                # `only_watertight=False` keeps open shells as separate bodies;
                # the stricter default would silently merge them with the main body.
                components = geometry.split(only_watertight=False)
                summaries = []

                for component in components:
                    summaries.append({
                        "vertex_count":  int(len(component.vertices)),
                        "face_count":    int(len(component.faces)),
                        "is_watertight": bool(component.is_watertight),
                        "volume":        float(component.volume) if component.is_volume else None,
                        "area":          float(component.area),
                        "extents":       [ float(x) for x in component.extents ],
                    })

                return {
                    "component_count": len(summaries),
                    "components":      summaries,
                }

            return await self._run_in_executor(_analyze_connected_components)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_convex_hull(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_convex_hull() -> Dict[str, Any]:
                import trimesh

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)
                hull = geometry.convex_hull

                # Solidity = input_volume / hull_volume ∈ (0, 1]; closer to 1 means
                # the shape is nearly convex. Undefined when input isn't a closed
                # mesh (no meaningful input volume).
                solidity: Optional[float] = None

                if isinstance(geometry, trimesh.Trimesh) and geometry.is_volume and hull.volume > 0:
                    solidity = float(geometry.volume / hull.volume)

                return {
                    "hull_vertex_count": int(len(hull.vertices)),
                    "hull_face_count":   int(len(hull.faces)),
                    "hull_volume":       float(hull.volume),
                    "hull_area":         float(hull.area),
                    "solidity":          solidity,
                }

            return await self._run_in_executor(_analyze_convex_hull)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_oriented_bounding_box(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_oriented_bounding_box() -> Dict[str, Any]:
                import numpy as np

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)
                obb = geometry.bounding_box_oriented

                transform = np.asarray(obb.primitive.transform, dtype=float)
                extents = np.asarray(obb.primitive.extents, dtype=float)

                # 3x3 rotation block holds the OBB's local axes in world space;
                # translation is the OBB center.
                axes = transform[:3, :3]
                center = transform[:3, 3]

                return {
                    "extents":   [ float(x) for x in extents ],
                    "center":    [ float(x) for x in center ],
                    "axes":      [ [ float(v) for v in row ] for row in axes.T ],
                    "volume":    float(extents.prod()),
                    "transform": [ [ float(v) for v in row ] for row in transform ],
                }

            return await self._run_in_executor(_analyze_oriented_bounding_box)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_inertia(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_inertia() -> Dict[str, Any]:
                import trimesh

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)

                if isinstance(geometry, trimesh.PointCloud):
                    raise ValueError("Inertia is undefined for point cloud inputs; provide a mesh.")

                # Inertia tensor is only physically meaningful for a closed,
                # winding-consistent mesh (uniform density assumed).
                if not geometry.is_volume:
                    return {
                        "is_volume":            False,
                        "moment_inertia":       None,
                        "principal_components": None,
                        "principal_vectors":    None,
                    }

                return {
                    "is_volume":            True,
                    "moment_inertia":       [ [ float(v) for v in row ] for row in geometry.moment_inertia ],
                    "principal_components": [ float(x) for x in geometry.principal_inertia_components ],
                    "principal_vectors":    [ [ float(v) for v in row ] for row in geometry.principal_inertia_vectors ],
                }

            return await self._run_in_executor(_analyze_inertia)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_mesh_quality(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_mesh_quality() -> Dict[str, Any]:
                import trimesh

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)

                if isinstance(geometry, trimesh.PointCloud):
                    raise ValueError("Mesh quality metrics are undefined for point cloud inputs; provide a mesh.")

                face_count = int(len(geometry.faces))
                degenerate_face_count = int((~geometry.nondegenerate_faces()).sum())
                unique_face_count = int(len(geometry.unique_faces()))
                duplicate_face_count = face_count - unique_face_count

                # A boundary edge belongs to exactly one face; a non-manifold edge
                # belongs to 3+. trimesh exposes face_adjacency_edges (2-face edges);
                # the complement w.r.t. edges_unique identifies both extremes.
                edges_unique = geometry.edges_unique
                face_adjacency_edges = geometry.face_adjacency_edges
                edge_set = { tuple(sorted(edge)) for edge in edges_unique.tolist() }
                adjacency_set = { tuple(sorted(edge)) for edge in face_adjacency_edges.tolist() }
                boundary_edge_count = len(edge_set - adjacency_set)

                return {
                    "is_watertight":          bool(geometry.is_watertight),
                    "is_winding_consistent":  bool(geometry.is_winding_consistent),
                    "vertex_count":           int(len(geometry.vertices)),
                    "face_count":             face_count,
                    "degenerate_face_count":  degenerate_face_count,
                    "duplicate_face_count":   duplicate_face_count,
                    "boundary_edge_count":    boundary_edge_count,
                }

            return await self._run_in_executor(_analyze_mesh_quality)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_hole_detection(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_hole_detection() -> Dict[str, Any]:
                import trimesh
                import numpy as np

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)

                if isinstance(geometry, trimesh.PointCloud):
                    raise ValueError("Hole detection is undefined for point cloud inputs; provide a mesh.")

                if geometry.is_watertight:
                    return {
                        "is_watertight":         True,
                        "hole_count":            0,
                        "boundary_edge_count":   0,
                        "total_boundary_length": 0.0,
                        "hole_perimeters":       [],
                    }

                # outline() returns a Path3D whose entities are boundary loops.
                # Each entity's discrete vertices form a closed polyline around a hole.
                outline = geometry.outline()
                perimeters: List[float] = []
                total_edges = 0

                for entity in outline.entities:
                    points = outline.vertices[entity.points]
                    segments = np.diff(points, axis=0)
                    perimeter = float(np.linalg.norm(segments, axis=1).sum())
                    perimeters.append(perimeter)
                    total_edges += len(entity.points) - 1

                return {
                    "is_watertight":         False,
                    "hole_count":            len(perimeters),
                    "boundary_edge_count":   total_edges,
                    "total_boundary_length": float(sum(perimeters)),
                    "hole_perimeters":       perimeters,
                }

            return await self._run_in_executor(_analyze_hole_detection)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_principal_axes(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_principal_axes() -> Dict[str, Any]:
                import numpy as np

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)
                vertices = np.asarray(geometry.vertices, dtype=float)

                # Vertex-based PCA: covariance eigenvectors in descending variance
                # order. Unlike inertia-based axes this works on point clouds and
                # open meshes but weights every vertex equally (no area weighting).
                centered = vertices - vertices.mean(axis=0)
                covariance = (centered.T @ centered) / max(len(centered) - 1, 1)
                eigenvalues, eigenvectors = np.linalg.eigh(covariance)
                order = np.argsort(eigenvalues)[::-1]
                eigenvalues = eigenvalues[order]
                eigenvectors = eigenvectors[:, order]

                return {
                    "center":   [ float(x) for x in vertices.mean(axis=0) ],
                    "axes":     [ [ float(v) for v in eigenvectors[:, i] ] for i in range(3) ],
                    "variance": [ float(x) for x in eigenvalues ],
                }

            return await self._run_in_executor(_analyze_principal_axes)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_curvature(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_curvature() -> Dict[str, Any]:
                import trimesh
                import numpy as np

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)

                if isinstance(geometry, trimesh.PointCloud):
                    raise ValueError("Curvature is undefined for point cloud inputs; provide a mesh.")

                radius = params["radius"]

                if radius is None:
                    # Default integration radius at 1% of the bbox diagonal keeps
                    # the measure stable across object scales.
                    extents = geometry.extents
                    radius = float(np.linalg.norm(extents)) * 0.01

                vertices = np.asarray(geometry.vertices, dtype=float)
                mean_curv = trimesh.curvature.discrete_mean_curvature_measure(geometry, vertices, radius)
                gauss_curv = trimesh.curvature.discrete_gaussian_curvature_measure(geometry, vertices, radius)

                def _stats(values: np.ndarray) -> Dict[str, float]:
                    return {
                        "mean":   float(values.mean()),
                        "std":    float(values.std()),
                        "min":    float(values.min()),
                        "max":    float(values.max()),
                        "median": float(np.median(values)),
                    }

                return {
                    "radius":             float(radius),
                    "vertex_count":       int(len(vertices)),
                    "mean_curvature":     _stats(mean_curv),
                    "gaussian_curvature": _stats(gauss_curv),
                }

            return await self._run_in_executor(_analyze_curvature)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_point_density(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_point_density() -> Dict[str, Any]:
                from scipy.spatial import cKDTree
                import numpy as np

                geometry = self._load_geometry(input_path, input_format)
                geometry = self._weld_geometry(geometry)
                points = np.asarray(geometry.vertices, dtype=float)
                point_count = int(len(points))

                if point_count < 2:
                    raise ValueError(f"Point density requires at least 2 points, got {point_count}.")

                k = params["k"]

                if k >= point_count:
                    raise ValueError(f"'k' ({k}) must be smaller than the point count ({point_count}).")

                # cKDTree.query returns (self_distance=0, nearest_1, ..., nearest_k)
                # when called with k+1; drop column 0 to skip the self-match.
                tree = cKDTree(points)
                distances, _ = tree.query(points, k=k + 1)
                neighbor_distances = distances[:, 1:]
                nearest_distances = neighbor_distances[:, 0]
                mean_neighbor_distance = neighbor_distances.mean(axis=1)

                bbox_extents = points.max(axis=0) - points.min(axis=0)
                bbox_volume = float(bbox_extents.prod()) if np.all(bbox_extents > 0) else None

                return {
                    "point_count":             point_count,
                    "k":                       k,
                    "mean_nearest_distance":   float(nearest_distances.mean()),
                    "median_nearest_distance": float(np.median(nearest_distances)),
                    "std_nearest_distance":    float(nearest_distances.std()),
                    "mean_neighbor_distance":  float(mean_neighbor_distance.mean()),
                    "bbox_volume":             bbox_volume,
                    "density_per_bbox_volume": point_count / bbox_volume if bbox_volume else None,
                }

            return await self._run_in_executor(_analyze_point_density)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _analyze_color_stats(
        self,
        source: MediaSource,
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken],
    ) -> Dict[str, Any]:
        input_path, input_format, spooled = await self._resolve_input(source)

        try:
            def _analyze_color_stats() -> Dict[str, Any]:
                import trimesh
                import numpy as np

                # Welding would drop per-vertex colors; only flatten Scene inputs.
                geometry = self._load_geometry(input_path, input_format)
                geometry = self._flatten_geometry(geometry)

                # PointCloud exposes a `colors` attribute; meshes carry color via
                # `visual.vertex_colors` (ColorVisuals). TextureVisuals (uv-mapped)
                # are not sampled here — reporting texture color would require
                # decoding the image and averaging per-vertex sampled values.
                if isinstance(geometry, trimesh.PointCloud):
                    colors = np.asarray(geometry.colors) if geometry.colors is not None else None
                else:
                    visual = geometry.visual
                    colors = np.asarray(visual.vertex_colors) if isinstance(visual, trimesh.visual.ColorVisuals) else None

                if colors is None or len(colors) == 0:
                    return {
                        "has_colors":   False,
                        "color_count":  0,
                        "channel_count": 0,
                    }

                channel_count = int(colors.shape[1])
                rgb = colors[:, :3].astype(float)
                has_alpha = channel_count >= 4

                return {
                    "has_colors":    True,
                    "has_alpha":     has_alpha,
                    "color_count":   int(len(colors)),
                    "channel_count": channel_count,
                    "mean_rgb":      [ float(x) for x in rgb.mean(axis=0) ],
                    "std_rgb":       [ float(x) for x in rgb.std(axis=0) ],
                    "min_rgb":       [ float(x) for x in rgb.min(axis=0) ],
                    "max_rgb":       [ float(x) for x in rgb.max(axis=0) ],
                    "mean_alpha":    float(colors[:, 3].astype(float).mean()) if has_alpha else None,
                }

            return await self._run_in_executor(_analyze_color_stats)
        finally:
            self._cleanup_input(input_path, spooled)

    async def _resolve_input(self, source: MediaSource) -> Tuple[str, str, bool]:
        input_path, spooled = await MediaInputPathResolver().resolve(source, default_format=source.format)
        input_format = source.format or (get_file_extension(input_path) if input_path else None)

        if not input_format:
            raise RuntimeError("Cannot determine 3D model input format.")

        return input_path, input_format, spooled

    def _load_geometry(self, input_path: str, input_format: str) -> Any:
        """Load a 3D source raw; may return Scene, Trimesh, or PointCloud."""
        import trimesh

        # cascadio only registers its `step`/`stp` loaders in trimesh when it is
        # imported in-process at least once.
        if input_format in ("step", "stp"):
            import cascadio  # noqa: F401  # pyright: ignore[reportMissingImports]

        geometry = trimesh.load(input_path, file_type=input_format)

        if isinstance(geometry, trimesh.Scene) and len(geometry.geometry) == 0:
            raise ValueError("Scene contains no geometry.")

        return geometry

    def _weld_geometry(self, geometry: Any) -> Any:
        """Flatten Scenes and merge coincident vertices so split-vertex glTF/GLB inputs recover topology.

        glTF/GLB exporters duplicate every vertex on a crease (per-face normals) and UV seam, so a
        closed solid arrives as disconnected faces. Each scene node is welded on its own so that
        touching assembly parts stay separate bodies; the primitives of one glTF mesh (one per
        material, grouped under a shared parent) are welded together.
        """
        import trimesh

        if isinstance(geometry, trimesh.Scene):
            if all(isinstance(item, trimesh.Trimesh) for item in geometry.geometry.values()):
                return self._weld_scene(geometry)

            geometry = geometry.to_geometry() if hasattr(geometry, "to_geometry") else geometry.dump(concatenate=True)

        if isinstance(geometry, trimesh.Trimesh):
            return self._weld_mesh(geometry)

        return geometry

    def _flatten_geometry(self, geometry: Any) -> Any:
        """Flatten Scene inputs without welding; preserves per-vertex attributes like colors."""
        import trimesh

        if isinstance(geometry, trimesh.Scene):
            return geometry.to_geometry() if hasattr(geometry, "to_geometry") else geometry.dump(concatenate=True)

        return geometry

    def _weld_scene(self, scene: trimesh.Scene) -> trimesh.Trimesh:
        import trimesh

        parents = scene.graph.transforms.parents
        groups: Dict[str, List[trimesh.Trimesh]] = {}

        for node in scene.graph.nodes_geometry:
            transform, geometry_name = scene.graph[node]
            source = scene.geometry[geometry_name]

            # apply_transform flips winding for mirrored instances (negative determinant).
            piece = trimesh.Trimesh(vertices=source.vertices, faces=source.faces, process=False)
            piece.apply_transform(transform)

            key = parents.get(node, node) if source.metadata.get("from_gltf_primitive") else node
            groups.setdefault(key, []).append(piece)

        welded = [ self._weld_mesh(trimesh.util.concatenate(pieces)) for pieces in groups.values() ]

        return welded[0] if len(welded) == 1 else trimesh.util.concatenate(welded)

    def _weld_mesh(self, mesh: trimesh.Trimesh) -> trimesh.Trimesh:
        import trimesh

        return trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces, process=True)

    def _cleanup_input(self, input_path: Optional[str], spooled: bool) -> None:
        if spooled and input_path:
            try:
                os.remove(input_path)
            except FileNotFoundError:
                pass

@register_model_3d_analyzer_driver(Model3DAnalyzerDriverType.NATIVE)
class NativeModel3DAnalyzerDriver(Model3DAnalyzerDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "trimesh", "numpy", "scipy" ]

    async def _run(
        self,
        action: Model3DAnalyzerActionConfig,
        context: ComponentActionContext,
    ) -> Any:
        return await NativeModel3DAnalyzerAction(
            self.owner,
            action,
        ).run(context)
