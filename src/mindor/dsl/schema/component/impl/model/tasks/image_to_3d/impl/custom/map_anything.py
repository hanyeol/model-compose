from typing import Literal, Union, List, Annotated
from pydantic import Field
from mindor.dsl.schema.action import MapAnythingImageTo3DModelActionConfig
from ..common import CommonImageTo3DModelComponentConfig
from .common import ImageTo3DModelFamily
from ....common import ModelDriverType, ModelProvider, ModelPrecision, HuggingfaceModelConfig, LocalModelConfig

# `facebook/map-anything-apache` is the Apache-2.0 release; the headline
# `facebook/map-anything` checkpoint is CC-BY-NC-4.0, so the Apache variant is
# the safer default for downstream reuse.
_DEFAULT_MODEL_REPOSITORY = "facebook/map-anything-apache"

MapAnythingImageTo3DModelConfig = Annotated[
    Union[
        HuggingfaceModelConfig,
        LocalModelConfig,
    ],
    Field(discriminator="provider")
]

class MapAnythingImageTo3DModelComponentConfig(CommonImageTo3DModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[ImageTo3DModelFamily.MAP_ANYTHING]
    model: MapAnythingImageTo3DModelConfig = Field(..., description="MapAnything checkpoint — a HuggingFace repo ID or a local directory.")
    actions: List[MapAnythingImageTo3DModelActionConfig] = Field(default_factory=list, description="Actions this image-to-3d component exposes to workflows.")

    @classmethod
    def is_supported_precision(cls, precision: ModelPrecision) -> bool:
        # The autocast path the model expects is bf16/fp16; fp8 isn't wired through.
        return precision in (ModelPrecision.FLOAT32, ModelPrecision.FLOAT16, ModelPrecision.BFLOAT16)

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.HUGGINGFACE

    @classmethod
    def _default_model_repository(cls) -> str:
        return _DEFAULT_MODEL_REPOSITORY
