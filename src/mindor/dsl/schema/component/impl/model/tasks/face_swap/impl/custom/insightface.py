from typing import Literal, Union, List, Optional, Annotated, Dict, Any
from enum import Enum
from pydantic import Field, model_validator
from mindor.dsl.schema.action import InsightfaceFaceSwapModelActionConfig
from ..common import CommonFaceSwapModelComponentConfig
from .common import FaceSwapModelFamily
from ....common import ModelDriverType, ModelProvider, HuggingfaceModelConfig, LocalModelConfig

_DEFAULT_MODEL_URL = "https://huggingface.co/ezioruan/inswapper_128.onnx/resolve/main/inswapper_128.onnx"

class InsightfaceFaceSwapModule(str, Enum):
    DETECTION       = "detection"
    RECOGNITION     = "recognition"
    GENDERAGE       = "genderage"
    LANDMARK_2D_106 = "landmark_2d_106"
    LANDMARK_3D_68  = "landmark_3d_68"

class InsightfaceFaceSwapLocalModelConfig(LocalModelConfig):
    @model_validator(mode="before")
    def apply_default_url(cls, values: Dict[str, Any]):
        if isinstance(values, dict) and not values.get("url"):
            values["url"] = _DEFAULT_MODEL_URL
        return values

    def _cache_subdir(self) -> str:
        return "insightface"

InsightfaceFaceSwapModelConfig = Annotated[
    Union[
        HuggingfaceModelConfig,
        InsightfaceFaceSwapLocalModelConfig
    ],
    Field(discriminator="provider")
]

class InsightfaceFaceSwapModelComponentConfig(CommonFaceSwapModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[FaceSwapModelFamily.INSIGHTFACE]
    model: InsightfaceFaceSwapModelConfig = Field(..., description="Face swap model identifier — a HuggingFace repo ID or a local path.")
    detector_model: str = Field(default="buffalo_l", description="InsightFace model pack used for face detection and alignment.")
    allowed_modules: Optional[List[InsightfaceFaceSwapModule]] = Field(default=None, description="InsightFace detector submodules to load (defaults to the full pack).")
    actions: List[InsightfaceFaceSwapModelActionConfig] = Field(default_factory=list, description="Actions this face swap component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.LOCAL
