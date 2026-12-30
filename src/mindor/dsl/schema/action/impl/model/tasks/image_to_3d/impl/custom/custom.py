from typing import Union
from .pixal3d.pixal3d import Pixal3DImageTo3DModelActionConfig
from .pixal3d.pixal3d_mv import Pixal3DMultiViewImageTo3DModelActionConfig
from .anigen import AniGenImageTo3DModelActionConfig
from .world_mirror import WorldMirrorImageTo3DModelActionConfig
from .hi3d import Hi3DImageTo3DModelActionConfig
from .triposplat import TripoSplatImageTo3DModelActionConfig
from .idol import IdolImageTo3DModelActionConfig
from .map_anything import MapAnythingImageTo3DModelActionConfig

CustomImageTo3DModelActionConfig = Union[
    Pixal3DImageTo3DModelActionConfig,
    Pixal3DMultiViewImageTo3DModelActionConfig,
    AniGenImageTo3DModelActionConfig,
    WorldMirrorImageTo3DModelActionConfig,
    Hi3DImageTo3DModelActionConfig,
    TripoSplatImageTo3DModelActionConfig,
    IdolImageTo3DModelActionConfig,
    MapAnythingImageTo3DModelActionConfig,
]
