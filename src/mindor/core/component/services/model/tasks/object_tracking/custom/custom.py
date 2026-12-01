from mindor.dsl.schema.component import ModelComponentConfig, ObjectTrackingModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.OBJECT_TRACKING, ModelDriverType.CUSTOM)
class CustomObjectTrackingTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ObjectTrackingModelFamily.YOLO:
            from .ultralytics import YoloObjectTrackingTaskDriver
            return YoloObjectTrackingTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
