from mindor.dsl.schema.component import ModelComponentConfig, HuggingfaceSpeechToTextModelArchitecture
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.SPEECH_TO_TEXT, ModelDriverType.HUGGINGFACE)
class HuggingfaceSpeechToTextTaskDriver:
    """Architecture dispatcher for the HuggingFace speech-to-text driver.

    The outer registry entry returns this class; `__new__` instantiates the
    per-architecture driver based on `component.architecture`.
    """

    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.architecture == HuggingfaceSpeechToTextModelArchitecture.AUTO:
            from .architectures.whisper import AutoHuggingfaceSpeechToTextTaskDriver
            return AutoHuggingfaceSpeechToTextTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceSpeechToTextModelArchitecture.WHISPER:
            from .architectures.whisper import WhisperHuggingfaceSpeechToTextTaskDriver
            return WhisperHuggingfaceSpeechToTextTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceSpeechToTextModelArchitecture.VOXTRAL:
            from .architectures.voxtral import VoxtralHuggingfaceSpeechToTextTaskDriver
            return VoxtralHuggingfaceSpeechToTextTaskDriver(owner, daemon)

        raise ValueError(f"Unknown architecture: {config.architecture}")
