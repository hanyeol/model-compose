from mindor.dsl.schema.component import ModelComponentConfig, ObjectDetectionModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.OBJECT_DETECTION, ModelDriverType.CUSTOM)
class CustomObjectDetectionTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ObjectDetectionModelFamily.YOLO:
            from .ultralytics import YoloObjectDetectionTaskDriver
            return YoloObjectDetectionTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
