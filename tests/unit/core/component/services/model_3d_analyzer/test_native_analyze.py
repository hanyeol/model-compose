"""Native model-3d-analyzer driver: welding split-vertex glTF inputs."""

from __future__ import annotations

import asyncio
import json
import os
import struct
import tempfile

import pytest

trimesh = pytest.importorskip("trimesh")
np      = pytest.importorskip("numpy")

from tests.async_helpers import make_mock_action_owner


def _export(mesh, suffix: str) -> str:
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as handle:
        path = handle.name
    mesh.export(path, file_type=suffix.lstrip("."))
    return path


@pytest.fixture
def paths():
    created = []

    def make(mesh, suffix=".glb"):
        path = _export(mesh, suffix)
        created.append(path)
        return path

    yield make

    for path in created:
        try:
            os.remove(path)
        except FileNotFoundError:
            pass


def _split_cube():
    """A closed 1 x 1 x 1 cube whose 8 corners are split into 36 vertices."""
    cube = trimesh.creation.box(extents=(1.0, 1.0, 1.0))
    cube.unmerge_vertices()
    return cube


def _analyze(metric: str, path: str, fmt: str = "glb", params=None):
    from mindor.core.component.services.model_3d_analyzer.drivers.native import (
        NativeModel3DAnalyzerAction,
    )

    class _Source:
        format = fmt

    async def _resolve_input(self, source):
        return path, fmt, False

    action = NativeModel3DAnalyzerAction.__new__(NativeModel3DAnalyzerAction)
    action.owner = make_mock_action_owner()
    action._resolve_input = _resolve_input.__get__(action)
    method = getattr(action, "_analyze_" + metric.replace("-", "_"))
    return asyncio.run(method(_Source(), params or {}, None))


def test_split_cube_glb_reads_as_split(paths):
    # Guard: the fixture really reproduces the problem in the raw load.
    loaded = trimesh.load(paths(_split_cube()), file_type="glb")
    if isinstance(loaded, trimesh.Scene):
        loaded = loaded.to_geometry() if hasattr(loaded, "to_geometry") else loaded.dump(concatenate=True)
    assert len(loaded.vertices) == 36
    assert not loaded.is_watertight


def test_volume_of_split_cube(paths):
    result = _analyze("volume", paths(_split_cube()))
    assert result["is_watertight"] is True
    assert result["is_volume"] is True
    assert result["volume"] == pytest.approx(1.0, rel=1e-6)


def test_mass_center_is_volumetric(paths):
    mesh = _split_cube()
    mesh.apply_translation((2.0, -1.0, 0.5))
    result = _analyze("mass-center", paths(mesh))
    assert result["method"] == "volumetric"
    assert result["volume"] == pytest.approx(1.0, rel=1e-6)
    assert result["mass_center"] == pytest.approx([2.0, -1.0, 0.5], abs=1e-6)


def test_inertia_of_split_cube(paths):
    result = _analyze("inertia", paths(_split_cube()))
    assert result["is_volume"] is True
    # Unit density, unit cube about its center: I = m (a^2 + b^2) / 12 = 1/6.
    assert np.diag(np.asarray(result["moment_inertia"])) == pytest.approx([1 / 6] * 3, rel=1e-6)


def test_mesh_quality_and_topology_of_split_cube(paths):
    path = paths(_split_cube())
    quality = _analyze("mesh-quality", path)
    assert quality["is_watertight"] is True
    assert quality["vertex_count"] == 8
    assert quality["boundary_edge_count"] == 0

    topology = _analyze("topology", path)
    assert topology["body_count"] == 1
    assert topology["genus"] == 0

    components = _analyze("connected-components", path)
    assert components["component_count"] == 1


def test_real_hole_is_still_reported(paths):
    # Welding must not hide a genuinely open mesh: drop the two +Z triangles.
    cube = trimesh.creation.box(extents=(1.0, 1.0, 1.0))
    keep = cube.face_normals[:, 2] < 0.5
    assert (~keep).sum() == 2
    open_box = trimesh.Trimesh(vertices=cube.vertices, faces=cube.faces[keep], process=False)
    open_box.unmerge_vertices()

    result = _analyze("hole-detection", paths(open_box))
    assert result["is_watertight"] is False
    assert result["hole_count"] == 1
    assert result["total_boundary_length"] == pytest.approx(4.0, rel=1e-6)

    volume = _analyze("volume", paths(open_box))
    assert volume["volume"] is None


def test_multi_node_scene_is_flattened_with_transforms(paths):
    scene = trimesh.Scene()
    for offset in (0.0, 3.0):
        cube = _split_cube()
        scene.add_geometry(cube, transform=trimesh.transformations.translation_matrix((offset, 0.0, 0.0)))

    path = paths(scene)
    components = _analyze("connected-components", path)
    assert components["component_count"] == 2
    assert all(c["is_watertight"] for c in components["components"])

    volume = _analyze("volume", path)
    assert volume["volume"] == pytest.approx(2.0, rel=1e-6)


def test_touching_objects_are_welded_separately(paths):
    # Two cubes sharing a face, as two parts of an assembly. Welding the
    # flattened scene would join them along that face and report it open.
    scene = trimesh.Scene()
    for offset in (0.0, 1.0):
        scene.add_geometry(_split_cube(), transform=trimesh.transformations.translation_matrix((offset, 0.0, 0.0)))

    path = paths(scene)
    volume = _analyze("volume", path)
    assert volume["is_watertight"] is True
    assert volume["volume"] == pytest.approx(2.0, rel=1e-6)

    components = _analyze("connected-components", path)
    assert components["component_count"] == 2


def test_mirrored_instance_keeps_positive_volume(paths):
    scene = trimesh.Scene()
    scene.add_geometry(_split_cube(), transform=np.diag([-1.0, 1.0, 1.0, 1.0]))

    result = _analyze("volume", paths(scene))
    assert result["is_volume"] is True
    assert result["volume"] == pytest.approx(1.0, rel=1e-6)


def _multi_primitive_glb(path_factory):
    """Build a GLB whose cube surface is split over two primitives under one mesh/node.

    trimesh exports one mesh per scene geometry, so the JSON is rewritten to match the
    per-material primitive layout that Blender and other DCC tools produce.
    """
    cube = _split_cube()
    top = cube.face_normals[:, 2] > 0.5
    scene = trimesh.Scene()
    for name, mask in (("side", ~top), ("top", top)):
        part = trimesh.Trimesh(vertices=cube.vertices, faces=cube.faces[mask], process=False)
        part.remove_unreferenced_vertices()
        scene.add_geometry(part, geom_name=name)

    data = scene.export(file_type="glb")
    json_length = struct.unpack("<I", data[12:16])[0]
    header = json.loads(data[20:20 + json_length])
    binary = data[20 + json_length:]

    header["meshes"] = [ { "name": "cube", "primitives": [ m["primitives"][0] for m in header["meshes"] ] } ]
    header["nodes"] = [ { "name": "cube", "mesh": 0 } ]
    header["scenes"] = [ { "nodes": [ 0 ] } ]

    chunk = json.dumps(header).encode()
    chunk += b" " * (-len(chunk) % 4)
    body = struct.pack("<I4s", len(chunk), b"JSON") + chunk + binary
    glb = struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body

    # Reuse the fixture to reserve + register a temp path, then overwrite with the rewritten GLB.
    path = path_factory(trimesh.creation.box())
    with open(path, "wb") as handle:
        handle.write(glb)
    return path


def test_primitives_of_one_mesh_are_welded_together(paths):
    path = _multi_primitive_glb(paths)

    loaded = trimesh.load(path, file_type="glb")
    assert len(loaded.geometry) == 2  # guard: really two primitives

    volume = _analyze("volume", path)
    assert volume["is_watertight"] is True
    assert volume["volume"] == pytest.approx(1.0, rel=1e-6)


def test_color_stats_keep_vertex_colors(paths):
    cube = _split_cube()
    colors = np.tile(np.array([[255, 0, 0, 255]], dtype=np.uint8), (len(cube.vertices), 1))
    cube.visual = trimesh.visual.ColorVisuals(cube, vertex_colors=colors)

    result = _analyze("color-stats", paths(cube))
    assert result["has_colors"] is True
    assert result["color_count"] == 36
    assert result["mean_rgb"] == pytest.approx([255.0, 0.0, 0.0])


def test_stl_input_unchanged(paths):
    # STL was already merged on load; welding again must be a no-op.
    result = _analyze("volume", paths(_split_cube(), ".stl"), fmt="stl")
    assert result["is_volume"] is True
    assert result["volume"] == pytest.approx(1.0, rel=1e-6)
