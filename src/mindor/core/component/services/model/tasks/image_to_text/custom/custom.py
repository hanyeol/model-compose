from mindor.dsl.schema.component import ModelComponentConfig, ImageToTextModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_TO_TEXT, ModelDriverType.CUSTOM)
class CustomImageToTextTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ImageToTextModelFamily.RAPIDOCR:
            from .rapidocr import RapidOcrImageToTextTaskDriver
            return RapidOcrImageToTextTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
