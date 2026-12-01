from mindor.dsl.schema.component import ModelComponentConfig, VoiceActivityDetectionModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.VOICE_ACTIVITY_DETECTION, ModelDriverType.CUSTOM)
class CustomVoiceActivityDetectionTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == VoiceActivityDetectionModelFamily.SILERO:
            from .silero import SileroVoiceActivityDetectionTaskDriver
            return SileroVoiceActivityDetectionTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
