from mindor.dsl.schema.component import ModelComponentConfig, ImageSegmentationModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_SEGMENTATION, ModelDriverType.CUSTOM)
class CustomImageSegmentationTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ImageSegmentationModelFamily.SAM:
            from .ultralytics import SamImageSegmentationTaskDriver
            return SamImageSegmentationTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
