from typing import Literal, List, Optional
from enum import Enum
from pydantic import Field
from mindor.dsl.schema.action import InsightfaceFaceEmbeddingModelActionConfig
from ..common import CommonFaceEmbeddingModelComponentConfig
from .common import FaceEmbeddingModelFamily
from ....common import ModelDriverType

class InsightfaceFaceEmbeddingModule(str, Enum):
    DETECTION       = "detection"
    RECOGNITION     = "recognition"
    GENDERAGE       = "genderage"
    LANDMARK_2D_106 = "landmark_2d_106"
    LANDMARK_3D_68  = "landmark_3d_68"

class InsightfaceFaceEmbeddingModelComponentConfig(CommonFaceEmbeddingModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[FaceEmbeddingModelFamily.INSIGHTFACE]
    allowed_modules: Optional[List[InsightfaceFaceEmbeddingModule]] = Field(default=None, description="InsightFace submodules to load (defaults to the full pack).")
    actions: List[InsightfaceFaceEmbeddingModelActionConfig] = Field(default_factory=list, description="Actions this face embedding component exposes to workflows.")
