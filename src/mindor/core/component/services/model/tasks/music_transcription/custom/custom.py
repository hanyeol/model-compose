from mindor.dsl.schema.component import ModelComponentConfig, MusicTranscriptionModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.MUSIC_TRANSCRIPTION, ModelDriverType.CUSTOM)
class CustomMusicTranscriptionTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == MusicTranscriptionModelFamily.BASIC_PITCH:
            from .basic_pitch import BasicPitchMusicTranscriptionTaskDriver
            return BasicPitchMusicTranscriptionTaskDriver(owner, daemon)

        if config.family == MusicTranscriptionModelFamily.PIANO_TRANSCRIPTION:
            from .piano_transcription import PianoTranscriptionMusicTranscriptionTaskDriver
            return PianoTranscriptionMusicTranscriptionTaskDriver(owner, daemon)

        if config.family == MusicTranscriptionModelFamily.GAME:
            from .game import GameMusicTranscriptionTaskDriver
            return GameMusicTranscriptionTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
