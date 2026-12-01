from mindor.dsl.schema.component import ModelComponentConfig, FaceTrackingModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.FACE_TRACKING, ModelDriverType.CUSTOM)
class CustomFaceTrackingTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == FaceTrackingModelFamily.INSIGHTFACE:
            from .insightface import InsightfaceFaceTrackingTaskDriver
            return InsightfaceFaceTrackingTaskDriver(owner, daemon)

        if config.family == FaceTrackingModelFamily.YOLO:
            from .ultralytics import YoloFaceTrackingTaskDriver
            return YoloFaceTrackingTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
