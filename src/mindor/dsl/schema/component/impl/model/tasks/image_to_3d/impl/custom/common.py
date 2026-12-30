from enum import Enum

class ImageTo3DModelFamily(str, Enum):
    PIXAL3D     = "pixal3d"
    PIXAL3D_MV  = "pixal3d-mv"
    ANIGEN      = "anigen"
    WORLD_MIRROR = "world-mirror"
    HI3D        = "hi3d"
    TRIPOSPLAT  = "triposplat"
    IDOL        = "idol"
    MAP_ANYTHING = "map-anything"
