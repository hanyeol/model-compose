from mindor.dsl.schema.component import ModelComponentConfig, MusicPitchEstimationModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.MUSIC_PITCH_ESTIMATION, ModelDriverType.CUSTOM)
class CustomMusicPitchEstimationTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == MusicPitchEstimationModelFamily.PESTO:
            from .pesto.pesto import PestoMusicPitchEstimationTaskDriver
            return PestoMusicPitchEstimationTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
