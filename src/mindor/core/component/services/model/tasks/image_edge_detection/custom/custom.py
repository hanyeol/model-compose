from mindor.dsl.schema.component import ModelComponentConfig, ImageEdgeDetectionModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_EDGE_DETECTION, ModelDriverType.CUSTOM)
class CustomImageEdgeDetectionTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ImageEdgeDetectionModelFamily.HED:
            from .hed import HedImageEdgeDetectionTaskDriver
            return HedImageEdgeDetectionTaskDriver(owner, daemon)

        if config.family == ImageEdgeDetectionModelFamily.PIDINET:
            from .pidinet import PidinetImageEdgeDetectionTaskDriver
            return PidinetImageEdgeDetectionTaskDriver(owner, daemon)

        if config.family == ImageEdgeDetectionModelFamily.LINEART:
            from .lineart import LineartImageEdgeDetectionTaskDriver
            return LineartImageEdgeDetectionTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
