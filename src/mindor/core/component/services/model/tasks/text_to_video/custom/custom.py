from mindor.dsl.schema.component import ModelComponentConfig, TextToVideoModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.TEXT_TO_VIDEO, ModelDriverType.CUSTOM)
class CustomTextToVideoTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == TextToVideoModelFamily.WAN:
            from .wan import WanTextToVideoTaskDriver
            return WanTextToVideoTaskDriver(owner, daemon)

        if config.family == TextToVideoModelFamily.MINIMAX_H3:
            from .minimax_h3.minimax_h3 import MinimaxH3TextToVideoTaskDriver
            return MinimaxH3TextToVideoTaskDriver(owner, daemon)

        if config.family == TextToVideoModelFamily.PI_H3:
            from .pi_h3 import PiH3TextToVideoTaskDriver
            return PiH3TextToVideoTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
