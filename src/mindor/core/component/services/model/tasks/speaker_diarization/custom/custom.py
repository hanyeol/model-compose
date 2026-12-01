from mindor.dsl.schema.component import ModelComponentConfig, SpeakerDiarizationModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.SPEAKER_DIARIZATION, ModelDriverType.CUSTOM)
class CustomSpeakerDiarizationTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == SpeakerDiarizationModelFamily.PYANNOTE:
            from .pyannote import PyannoteSpeakerDiarizationTaskDriver
            return PyannoteSpeakerDiarizationTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
