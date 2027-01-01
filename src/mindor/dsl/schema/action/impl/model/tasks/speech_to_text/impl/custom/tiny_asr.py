from ..common import CommonSpeechToTextModelActionConfig

class TinyAsrSpeechToTextModelActionConfig(CommonSpeechToTextModelActionConfig):
    # TinyASR exposes no per-call decoding parameters beyond the language; beam
    # width and thread count are fixed at Model construction time on the
    # component side.
    pass
