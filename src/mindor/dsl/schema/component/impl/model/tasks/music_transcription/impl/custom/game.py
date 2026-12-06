from typing import Literal, List
from pydantic import Field
from mindor.dsl.schema.action import GameMusicTranscriptionModelActionConfig
from ..common import CommonMusicTranscriptionModelComponentConfig
from .common import MusicTranscriptionModelFamily
from ....common import ModelDriverType, ModelProvider, NamedModelConfig

class GameMusicTranscriptionModelComponentConfig(CommonMusicTranscriptionModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[MusicTranscriptionModelFamily.GAME]
    model: NamedModelConfig = Field(..., description="GAME bundle size: 'small', 'medium', or 'large'; downloaded from the openvpi/GAME release on first use.")
    actions: List[GameMusicTranscriptionModelActionConfig] = Field(default_factory=list, description="Actions this music transcription component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.NAMED

    @classmethod
    def _default_model_name(cls) -> str:
        return "medium"
