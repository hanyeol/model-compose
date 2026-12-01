from mindor.dsl.schema.component import ModelComponentConfig, ImageDeblurringModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_DEBLURRING, ModelDriverType.CUSTOM)
class CustomImageDeblurringTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ImageDeblurringModelFamily.HI_DIFF:
            from .hi_diff import HiDiffImageDeblurringTaskDriver
            return HiDiffImageDeblurringTaskDriver(owner, daemon)

        if config.family == ImageDeblurringModelFamily.MISC_FILTER:
            from .misc_filter import MiscFilterImageDeblurringTaskDriver
            return MiscFilterImageDeblurringTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
