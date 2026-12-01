from mindor.dsl.schema.component import ModelComponentConfig, PoseTrackingModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.POSE_TRACKING, ModelDriverType.CUSTOM)
class CustomPoseTrackingTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == PoseTrackingModelFamily.YOLO:
            from .ultralytics import YoloPoseTrackingTaskDriver
            return YoloPoseTrackingTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
