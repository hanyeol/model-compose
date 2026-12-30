from mindor.dsl.schema.component import ModelComponentConfig, ImageTo3DModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_TO_3D, ModelDriverType.CUSTOM)
class CustomImageTo3DTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ImageTo3DModelFamily.PIXAL3D:
            from .pixal3d.pixal3d import Pixal3DImageTo3DTaskDriver
            return Pixal3DImageTo3DTaskDriver(owner, daemon)

        if config.family == ImageTo3DModelFamily.PIXAL3D_MV:
            from .pixal3d.pixal3d_mv import Pixal3DMultiViewImageTo3DTaskDriver
            return Pixal3DMultiViewImageTo3DTaskDriver(owner, daemon)

        if config.family == ImageTo3DModelFamily.ANIGEN:
            from .anigen import AniGenImageTo3DTaskDriver
            return AniGenImageTo3DTaskDriver(owner, daemon)

        if config.family == ImageTo3DModelFamily.WORLD_MIRROR:
            from .world_mirror import WorldMirrorImageTo3DTaskDriver
            return WorldMirrorImageTo3DTaskDriver(owner, daemon)

        if config.family == ImageTo3DModelFamily.HI3D:
            from .hi3d import Hi3DImageTo3DTaskDriver
            return Hi3DImageTo3DTaskDriver(owner, daemon)

        if config.family == ImageTo3DModelFamily.TRIPOSPLAT:
            from .triposplat import TripoSplatImageTo3DTaskDriver
            return TripoSplatImageTo3DTaskDriver(owner, daemon)

        if config.family == ImageTo3DModelFamily.IDOL:
            from .idol import IdolImageTo3DTaskDriver
            return IdolImageTo3DTaskDriver(owner, daemon)

        if config.family == ImageTo3DModelFamily.MAP_ANYTHING:
            from .map_anything import MapAnythingImageTo3DTaskDriver
            return MapAnythingImageTo3DTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
