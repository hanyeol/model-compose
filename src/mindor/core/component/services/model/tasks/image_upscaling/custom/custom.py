from mindor.dsl.schema.component import ModelComponentConfig, ImageUpscalingModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_UPSCALING, ModelDriverType.CUSTOM)
class CustomImageUpscalingTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ImageUpscalingModelFamily.ESRGAN:
            from .esrgan import EsrganImageUpscalingTaskDriver
            return EsrganImageUpscalingTaskDriver(owner, daemon)

        if config.family == ImageUpscalingModelFamily.REAL_ESRGAN:
            from .real_esrgan import RealEsrganImageUpscalingTaskDriver
            return RealEsrganImageUpscalingTaskDriver(owner, daemon)

        if config.family == ImageUpscalingModelFamily.LDSR:
            from .ldsr import LdsrImageUpscalingTaskDriver
            return LdsrImageUpscalingTaskDriver(owner, daemon)

        if config.family == ImageUpscalingModelFamily.SWINIR:
            from .swinir import SwinIRImageUpscalingTaskDriver
            return SwinIRImageUpscalingTaskDriver(owner, daemon)

        if config.family == ImageUpscalingModelFamily.HAT:
            from .hat import HatImageUpscalingTaskDriver
            return HatImageUpscalingTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
