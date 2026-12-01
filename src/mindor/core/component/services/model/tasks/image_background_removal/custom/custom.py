from mindor.dsl.schema.component import ModelComponentConfig, ImageBackgroundRemovalModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_BACKGROUND_REMOVAL, ModelDriverType.CUSTOM)
class CustomImageBackgroundRemovalTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ImageBackgroundRemovalModelFamily.BIREFNET:
            from .birefnet import BiRefNetImageBackgroundRemovalTaskDriver
            return BiRefNetImageBackgroundRemovalTaskDriver(owner, daemon)

        if config.family == ImageBackgroundRemovalModelFamily.BEN2:
            from .ben2 import Ben2ImageBackgroundRemovalTaskDriver
            return Ben2ImageBackgroundRemovalTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
