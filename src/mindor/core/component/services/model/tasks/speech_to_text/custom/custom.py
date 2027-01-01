from mindor.dsl.schema.component import ModelComponentConfig, SpeechToTextModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.SPEECH_TO_TEXT, ModelDriverType.CUSTOM)
class CustomSpeechToTextTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == SpeechToTextModelFamily.FASTER_WHISPER:
            from .faster_whisper import FasterWhisperSpeechToTextTaskDriver
            return FasterWhisperSpeechToTextTaskDriver(owner, daemon)

        if config.family == SpeechToTextModelFamily.FUN_ASR:
            from .fun_asr import FunAsrSpeechToTextTaskDriver
            return FunAsrSpeechToTextTaskDriver(owner, daemon)

        if config.family == SpeechToTextModelFamily.CRISPER_WHISPER:
            from .crisper_whisper import CrisperWhisperSpeechToTextTaskDriver
            return CrisperWhisperSpeechToTextTaskDriver(owner, daemon)

        if config.family == SpeechToTextModelFamily.VIBEVOICE:
            from .vibevoice import VibeVoiceSpeechToTextTaskDriver
            return VibeVoiceSpeechToTextTaskDriver(owner, daemon)

        if config.family == SpeechToTextModelFamily.TINY_ASR:
            from .tiny_asr import TinyAsrSpeechToTextTaskDriver
            return TinyAsrSpeechToTextTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
