from mindor.dsl.schema.component import ModelComponentConfig, HandDetectionModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.HAND_DETECTION, ModelDriverType.CUSTOM)
class CustomHandDetectionTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == HandDetectionModelFamily.BLAZEHAND:
            from .mediapipe import BlazeHandHandDetectionTaskDriver
            return BlazeHandHandDetectionTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
