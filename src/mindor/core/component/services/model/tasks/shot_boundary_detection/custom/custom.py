from mindor.dsl.schema.component import ModelComponentConfig, ShotBoundaryDetectionModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.SHOT_BOUNDARY_DETECTION, ModelDriverType.CUSTOM)
class CustomShotBoundaryDetectionTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ShotBoundaryDetectionModelFamily.TRANSNETV2:
            from .transnetv2 import TransNetV2ShotBoundaryDetectionTaskDriver
            return TransNetV2ShotBoundaryDetectionTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
