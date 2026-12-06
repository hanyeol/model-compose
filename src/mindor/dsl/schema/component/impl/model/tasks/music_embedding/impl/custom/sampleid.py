from typing import Literal, List
from pydantic import Field
from mindor.dsl.schema.action import MusicEmbeddingModelActionConfig
from ..common import CommonMusicEmbeddingModelComponentConfig
from .common import MusicEmbeddingModelFamily
from ....common import ModelDriverType, ModelProvider, NamedModelConfig

class SampleidMusicEmbeddingModelComponentConfig(CommonMusicEmbeddingModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[MusicEmbeddingModelFamily.SAMPLEID]
    model: NamedModelConfig = Field(..., description="Sample ID checkpoint name or local .ckpt path; downloaded from Zenodo on first use.")
    actions: List[MusicEmbeddingModelActionConfig] = Field(default_factory=list, description="Actions this music embedding component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.NAMED

    @classmethod
    def _default_model_name(cls) -> str:
        return "sampleid-best"
