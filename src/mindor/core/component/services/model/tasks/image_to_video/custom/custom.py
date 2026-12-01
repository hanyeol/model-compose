from mindor.dsl.schema.component import ModelComponentConfig, ImageToVideoModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_TO_VIDEO, ModelDriverType.CUSTOM)
class CustomImageToVideoTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ImageToVideoModelFamily.WAN:
            from .wan import WanImageToVideoTaskDriver
            return WanImageToVideoTaskDriver(owner, daemon)

        if config.family == ImageToVideoModelFamily.MINIMAX_H3:
            from .minimax_h3.minimax_h3 import MinimaxH3ImageToVideoTaskDriver
            return MinimaxH3ImageToVideoTaskDriver(owner, daemon)

        if config.family == ImageToVideoModelFamily.PI_H3:
            from .pi_h3 import PiH3ImageToVideoTaskDriver
            return PiH3ImageToVideoTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
