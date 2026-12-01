from mindor.dsl.schema.component import ModelComponentConfig, TextToSpeechModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.TEXT_TO_SPEECH, ModelDriverType.CUSTOM)
class CustomTextToSpeechTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == TextToSpeechModelFamily.QWEN:
            from .qwen import QwenTextToSpeechTaskDriver
            return QwenTextToSpeechTaskDriver(owner, daemon)

        if config.family == TextToSpeechModelFamily.KOKORO:
            from .kokoro import KokoroTextToSpeechTaskDriver
            return KokoroTextToSpeechTaskDriver(owner, daemon)

        if config.family == TextToSpeechModelFamily.CHATTERBOX:
            from .chatterbox import ChatterboxTextToSpeechTaskDriver
            return ChatterboxTextToSpeechTaskDriver(owner, daemon)

        if config.family == TextToSpeechModelFamily.LUXTTS:
            from .luxtts import LuxttsTextToSpeechTaskDriver
            return LuxttsTextToSpeechTaskDriver(owner, daemon)

        if config.family == TextToSpeechModelFamily.TADA:
            from .tada import TadaTextToSpeechTaskDriver
            return TadaTextToSpeechTaskDriver(owner, daemon)

        if config.family == TextToSpeechModelFamily.COSYVOICE:
            from .cosyvoice import CosyvoiceTextToSpeechTaskDriver
            return CosyvoiceTextToSpeechTaskDriver(owner, daemon)

        if config.family == TextToSpeechModelFamily.FIREREDTTS3:
            from .fireredtts3 import FireRedTextToSpeechTaskDriver
            return FireRedTextToSpeechTaskDriver(owner, daemon)

        if config.family == TextToSpeechModelFamily.SUPERTONIC:
            from .supertonic import SupertonicTextToSpeechTaskDriver
            return SupertonicTextToSpeechTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
