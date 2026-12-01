from mindor.dsl.schema.component import ModelComponentConfig, VideoToVideoModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.VIDEO_TO_VIDEO, ModelDriverType.CUSTOM)
class CustomVideoToVideoTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == VideoToVideoModelFamily.WAN:
            from .wan import WanVideoToVideoTaskDriver
            return WanVideoToVideoTaskDriver(owner, daemon)

        if config.family == VideoToVideoModelFamily.MINIMAX_H3:
            from .minimax_h3.minimax_h3 import MinimaxH3VideoToVideoTaskDriver
            return MinimaxH3VideoToVideoTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
