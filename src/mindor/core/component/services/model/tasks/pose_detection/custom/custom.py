from mindor.dsl.schema.component import ModelComponentConfig, PoseDetectionModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.POSE_DETECTION, ModelDriverType.CUSTOM)
class CustomPoseDetectionTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == PoseDetectionModelFamily.BLAZEPOSE:
            from .mediapipe import BlazePosePoseDetectionTaskDriver
            return BlazePosePoseDetectionTaskDriver(owner, daemon)

        if config.family == PoseDetectionModelFamily.YOLO:
            from .ultralytics import YoloPoseDetectionTaskDriver
            return YoloPoseDetectionTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
