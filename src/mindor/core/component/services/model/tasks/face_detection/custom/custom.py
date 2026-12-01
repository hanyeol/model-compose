from mindor.dsl.schema.component import ModelComponentConfig, FaceDetectionModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.FACE_DETECTION, ModelDriverType.CUSTOM)
class CustomFaceDetectionTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == FaceDetectionModelFamily.BLAZEFACE:
            from .mediapipe import BlazeFaceFaceDetectionTaskDriver
            return BlazeFaceFaceDetectionTaskDriver(owner, daemon)

        if config.family == FaceDetectionModelFamily.INSIGHTFACE:
            from .insightface import InsightfaceFaceDetectionTaskDriver
            return InsightfaceFaceDetectionTaskDriver(owner, daemon)

        if config.family == FaceDetectionModelFamily.YOLO:
            from .ultralytics import YoloFaceDetectionTaskDriver
            return YoloFaceDetectionTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
