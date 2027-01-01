from enum import Enum

class SpeechToTextModelFamily(str, Enum):
    FASTER_WHISPER  = "faster-whisper"
    CRISPER_WHISPER = "crisper-whisper"
    VIBEVOICE       = "vibevoice"
    FUN_ASR         = "fun-asr"
    TINY_ASR        = "tiny-asr"
