from mindor.dsl.schema.component import ModelComponentConfig, LipSyncModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.LIP_SYNC, ModelDriverType.CUSTOM)
class CustomLipSyncTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == LipSyncModelFamily.WAV2LIP:
            from .wav2lip import Wav2LipLipSyncTaskDriver
            return Wav2LipLipSyncTaskDriver(owner, daemon)

        if config.family == LipSyncModelFamily.LATENTSYNC:
            from .latentsync import LatentSyncLipSyncTaskDriver
            return LatentSyncLipSyncTaskDriver(owner, daemon)

        if config.family == LipSyncModelFamily.MUSETALK:
            from .musetalk import MuseTalkLipSyncTaskDriver
            return MuseTalkLipSyncTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
