from typing import Literal, Union, List, Optional, Annotated, Dict, Any
from enum import Enum
from pydantic import Field, model_validator
from mindor.dsl.schema.action import InsightfaceFaceDetectionModelActionConfig
from ..common import CommonFaceDetectionModelComponentConfig
from .common import FaceDetectionModelFamily
from ....common import ModelDriverType, ModelProvider, HuggingfaceModelConfig, LocalModelConfig

_DEFAULT_MODEL_URL = "https://github.com/deepinsight/insightface/releases/download/v0.7/antelopev2.zip"

class InsightfaceFaceDetectionModule(str, Enum):
    DETECTION       = "detection"
    RECOGNITION     = "recognition"
    GENDERAGE       = "genderage"
    LANDMARK_2D_106 = "landmark_2d_106"
    LANDMARK_3D_68  = "landmark_3d_68"

class InsightfaceFaceDetectionLocalModelConfig(LocalModelConfig):
    @model_validator(mode="before")
    def apply_default_url(cls, values: Dict[str, Any]):
        if isinstance(values, dict) and not values.get("url"):
            values["url"] = _DEFAULT_MODEL_URL
            # The antelopev2 pack ships as a .zip that expands into the pack
            # directory, so the provisioner must treat it as a bundled archive.
            values.setdefault("bundled", True)
        return values

    def _cache_subdir(self) -> str:
        return "insightface"

InsightfaceFaceDetectionModelConfig = Annotated[
    Union[
        HuggingfaceModelConfig,
        InsightfaceFaceDetectionLocalModelConfig
    ],
    Field(discriminator="provider")
]

class InsightfaceFaceDetectionModelComponentConfig(CommonFaceDetectionModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[FaceDetectionModelFamily.INSIGHTFACE]
    model: InsightfaceFaceDetectionModelConfig = Field(..., description="InsightFace detection pack identifier — a HuggingFace repo ID or a local pack path.")
    allowed_modules: Optional[List[InsightfaceFaceDetectionModule]] = Field(default=None, description="InsightFace submodules to load (defaults to the full pack).")
    actions: List[InsightfaceFaceDetectionModelActionConfig] = Field(default_factory=list, description="Actions this face detection component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.LOCAL
