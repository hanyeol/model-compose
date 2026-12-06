from typing import Literal, List
from pydantic import Field
from mindor.dsl.schema.action import BasicPitchMusicTranscriptionModelActionConfig
from ..common import CommonMusicTranscriptionModelComponentConfig
from .common import MusicTranscriptionModelFamily
from ....common import ModelDriverType, ModelProvider, NamedModelConfig

class BasicPitchMusicTranscriptionModelComponentConfig(CommonMusicTranscriptionModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[MusicTranscriptionModelFamily.BASIC_PITCH]
    model: NamedModelConfig = Field(..., description="Basic Pitch pretrained model name (e.g., icassp-2022).")
    actions: List[BasicPitchMusicTranscriptionModelActionConfig] = Field(default_factory=list, description="Actions this music transcription component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.NAMED

    @classmethod
    def _default_model_name(cls) -> str:
        return "icassp-2022"
