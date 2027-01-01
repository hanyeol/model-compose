from typing import Union
from .faster_whisper import FasterWhisperSpeechToTextModelActionConfig
from .fun_asr import FunAsrSpeechToTextModelActionConfig
from .crisper_whisper import CrisperWhisperSpeechToTextModelActionConfig
from .vibevoice import VibeVoiceSpeechToTextModelActionConfig
from .tiny_asr import TinyAsrSpeechToTextModelActionConfig

CustomSpeechToTextModelActionConfig = Union[
    FasterWhisperSpeechToTextModelActionConfig,
    FunAsrSpeechToTextModelActionConfig,
    CrisperWhisperSpeechToTextModelActionConfig,
    VibeVoiceSpeechToTextModelActionConfig,
    TinyAsrSpeechToTextModelActionConfig,
]
