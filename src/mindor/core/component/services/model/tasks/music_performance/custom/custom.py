from mindor.dsl.schema.component import ModelComponentConfig, MusicPerformanceModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.MUSIC_PERFORMANCE, ModelDriverType.CUSTOM)
class CustomMusicPerformanceTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == MusicPerformanceModelFamily.VIRTUOSO_NET:
            from .virtuoso_net import VirtuosoNetMusicPerformanceTaskDriver
            return VirtuosoNetMusicPerformanceTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
