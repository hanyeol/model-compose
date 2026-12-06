from typing import Literal, List
from pydantic import Field
from mindor.dsl.schema.action import DemucsMusicSourceSeparationModelActionConfig
from ..common import CommonMusicSourceSeparationModelComponentConfig
from .common import MusicSourceSeparationModelFamily
from ....common import ModelDriverType, ModelProvider, NamedModelConfig

class DemucsMusicSourceSeparationModelComponentConfig(CommonMusicSourceSeparationModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[MusicSourceSeparationModelFamily.DEMUCS]
    model: NamedModelConfig = Field(..., description="Demucs pretrained model name (e.g., htdemucs_ft, htdemucs, mdx_extra).")
    actions: List[DemucsMusicSourceSeparationModelActionConfig] = Field(default_factory=list, description="Actions this music source separation component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.NAMED

    @classmethod
    def _default_model_name(cls) -> str:
        return "htdemucs_ft"
