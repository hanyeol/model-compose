from typing import Literal, Union, List, Annotated
from pydantic import Field
from mindor.dsl.schema.action import TypedDecisionModelActionConfig
from ..common import CommonTypedDecisionModelComponentConfig
from .common import TypedDecisionModelFamily
from ....common import ModelDriverType, ModelProvider, HuggingfaceModelConfig, LocalModelConfig

ClefTypedDecisionModelConfig = Annotated[
    Union[
        HuggingfaceModelConfig,
        LocalModelConfig,
    ],
    Field(discriminator="provider")
]

class ClefTypedDecisionModelComponentConfig(CommonTypedDecisionModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[TypedDecisionModelFamily.CLEF]
    model: ClefTypedDecisionModelConfig = Field(..., description="Clef checkpoint — a HuggingFace repo ID or a local directory bundling the joint_schema_model module.")
    actions: List[TypedDecisionModelActionConfig] = Field(default_factory=list, description="Actions this typed decision component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.HUGGINGFACE

    @classmethod
    def _default_model_repository(cls) -> str:
        return "Cloudflare/clef"
