from mindor.dsl.schema.component import ModelComponentConfig, VoiceEmbeddingModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.VOICE_EMBEDDING, ModelDriverType.CUSTOM)
class CustomVoiceEmbeddingTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == VoiceEmbeddingModelFamily.PYANNOTE:
            from .pyannote import PyannoteVoiceEmbeddingTaskDriver
            return PyannoteVoiceEmbeddingTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
