from typing import Literal, Union, List, Annotated
from pydantic import Field
from mindor.dsl.schema.action import UniRigModel3DRiggingModelActionConfig
from ..common import CommonModel3DRiggingModelComponentConfig
from .common import Model3DRiggingModelFamily
from ....common import ModelDriverType, ModelProvider, HuggingfaceModelConfig, LocalModelConfig

_DEFAULT_MODEL_REPOSITORY = "VAST-AI/UniRig"

UniRigModel3DRiggingModelConfig = Annotated[
    Union[
        HuggingfaceModelConfig,
        LocalModelConfig,
    ],
    Field(discriminator="provider")
]

class UniRigModel3DRiggingModelComponentConfig(CommonModel3DRiggingModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[Model3DRiggingModelFamily.UNIRIG]
    model: UniRigModel3DRiggingModelConfig = Field(..., description="UniRig checkpoint — a HuggingFace repo ID or a local directory.")
    actions: List[UniRigModel3DRiggingModelActionConfig] = Field(default_factory=list, description="Actions this model-3d-rigging component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.HUGGINGFACE

    @classmethod
    def _default_model_repository(cls) -> str:
        return _DEFAULT_MODEL_REPOSITORY
