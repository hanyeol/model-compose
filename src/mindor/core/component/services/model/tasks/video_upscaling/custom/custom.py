from mindor.dsl.schema.component import ModelComponentConfig, VideoUpscalingModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.VIDEO_UPSCALING, ModelDriverType.CUSTOM)
class CustomVideoUpscalingTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == VideoUpscalingModelFamily.REAL_ESRGAN:
            from .real_esrgan import RealEsrganVideoUpscalingTaskDriver
            return RealEsrganVideoUpscalingTaskDriver(owner, daemon)

        if config.family == VideoUpscalingModelFamily.SEEDVR2:
            from .seedvr2 import SeedVR2VideoUpscalingTaskDriver
            return SeedVR2VideoUpscalingTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
