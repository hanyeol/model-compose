from typing import Literal, List
from pydantic import Field
from mindor.dsl.schema.action import PianoTranscriptionMusicTranscriptionModelActionConfig
from ..common import CommonMusicTranscriptionModelComponentConfig
from .common import MusicTranscriptionModelFamily
from ....common import ModelDriverType, ModelProvider, NamedModelConfig

class PianoTranscriptionMusicTranscriptionModelComponentConfig(CommonMusicTranscriptionModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[MusicTranscriptionModelFamily.PIANO_TRANSCRIPTION]
    model: NamedModelConfig = Field(..., description="ByteDance Piano Transcription checkpoint name; downloaded on first use.")
    actions: List[PianoTranscriptionMusicTranscriptionModelActionConfig] = Field(default_factory=list, description="Actions this music transcription component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.NAMED

    @classmethod
    def _default_model_name(cls) -> str:
        return "note_F1=0.9677_pedal_F1=0.9186.pth"
