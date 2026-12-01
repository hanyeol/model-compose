from mindor.dsl.schema.component import ModelComponentConfig, MusicGenerationModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.MUSIC_GENERATION, ModelDriverType.CUSTOM)
class CustomMusicGenerationTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == MusicGenerationModelFamily.ACE_STEP:
            from .ace_step import AceStepMusicGenerationTaskDriver
            return AceStepMusicGenerationTaskDriver(owner, daemon)

        if config.family == MusicGenerationModelFamily.MIDI_DDSP:
            from .midi_ddsp import MidiDdspMusicGenerationTaskDriver
            return MidiDdspMusicGenerationTaskDriver(owner, daemon)

        if config.family == MusicGenerationModelFamily.YUE2:
            from .yue2 import Yue2MusicGenerationTaskDriver
            return Yue2MusicGenerationTaskDriver(owner, daemon)

        if config.family == MusicGenerationModelFamily.MINIMAX_MUSIC3:
            from .minimax_music3 import MinimaxMusic3MusicGenerationTaskDriver
            return MinimaxMusic3MusicGenerationTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
