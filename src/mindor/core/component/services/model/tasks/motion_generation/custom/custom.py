from mindor.dsl.schema.component import ModelComponentConfig, MotionGenerationModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.MOTION_GENERATION, ModelDriverType.CUSTOM)
class CustomMotionGenerationTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == MotionGenerationModelFamily.KIMODO:
            from .kimodo import KimodoMotionGenerationTaskDriver
            return KimodoMotionGenerationTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
