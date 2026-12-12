from enum import Enum
from typing import Literal, Union, List, Annotated
from pydantic import Field
from mindor.dsl.schema.action import WorldMirrorImageTo3DModelActionConfig
from ..common import CommonImageTo3DModelComponentConfig
from .common import ImageTo3DModelFamily
from ....common import ModelDriverType, ModelProvider, ModelPrecision, HuggingfaceModelConfig, LocalModelConfig

class WorldMirrorHead(str, Enum):
    CAMERA = "camera"
    DEPTH  = "depth"
    NORMAL = "normal"
    POINTS = "points"
    GS     = "gs"

# `tencent/HY-World-2.0` bundles the full HY-World 2.0 model family (hundreds
# of GB) side by side under per-model subdirectories; the WorldMirror weights
# live under `HY-WorldMirror-2.0/` (hanyeol/model-compose#156).
_DEFAULT_MODEL_REPOSITORY = "tencent/HY-World-2.0"
_DEFAULT_MODEL_SUBFOLDER = "HY-WorldMirror-2.0"

WorldMirrorImageTo3DModelConfig = Annotated[
    Union[
        HuggingfaceModelConfig,
        LocalModelConfig,
    ],
    Field(discriminator="provider")
]

class WorldMirrorImageTo3DModelComponentConfig(CommonImageTo3DModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[ImageTo3DModelFamily.WORLD_MIRROR]
    model: WorldMirrorImageTo3DModelConfig = Field(..., description="WorldMirror checkpoint — a HuggingFace repo ID or a local directory.")
    disable_heads: List[WorldMirrorHead] = Field(default_factory=list, description="Prediction heads to disable and free from memory.")
    actions: List[WorldMirrorImageTo3DModelActionConfig] = Field(default_factory=list, description="Actions this image-to-3d component exposes to workflows.")

    @classmethod
    def is_supported_precision(cls, precision: ModelPrecision) -> bool:
        # Upstream only exposes a bfloat16 toggle; fp16 / fp8 aren't wired through.
        return precision in (ModelPrecision.FLOAT32, ModelPrecision.BFLOAT16)

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.HUGGINGFACE

    @classmethod
    def _default_model_repository(cls) -> str:
        return _DEFAULT_MODEL_REPOSITORY

    @classmethod
    def _default_model_subfolder(cls) -> str:
        return _DEFAULT_MODEL_SUBFOLDER
