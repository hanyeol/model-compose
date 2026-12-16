from enum import Enum

class Model3DFormat(str, Enum):
    GLB  = "glb"
    GLTF = "gltf"
    OBJ  = "obj"
    PLY  = "ply"
    FBX  = "fbx"
    STL  = "stl"
    LAS  = "las"
    LAZ  = "laz"
    E57  = "e57"
    IFC  = "ifc"

# PLY is intentionally omitted from both sets: it round-trips as either a mesh
# or a point cloud depending on the source's element declarations.
# IFC is classified as mesh because it tessellates into one before any downstream
# consumer sees it; BIM semantics do not survive the conversion.
_MESH_MODEL_3D_FORMATS = frozenset({
    Model3DFormat.GLB,
    Model3DFormat.GLTF,
    Model3DFormat.OBJ,
    Model3DFormat.FBX,
    Model3DFormat.STL,
    Model3DFormat.IFC,
})

_POINT_CLOUD_MODEL_3D_FORMATS = frozenset({
    Model3DFormat.LAS,
    Model3DFormat.LAZ,
    Model3DFormat.E57,
})

def is_mesh_model_3d_format(format: str) -> bool:
    return format in _MESH_MODEL_3D_FORMATS

def is_point_cloud_model_3d_format(format: str) -> bool:
    return format in _POINT_CLOUD_MODEL_3D_FORMATS
