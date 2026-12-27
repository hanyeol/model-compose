from typing import Literal
from enum import Enum
from pydantic import Field
from ...common import CommonComponentConfig, ComponentType

class Model3DAnalyzerDriverType(str, Enum):
    NATIVE = "native"

class CommonModel3DAnalyzerComponentConfig(CommonComponentConfig):
    type: Literal[ComponentType.MODEL_3D_ANALYZER]
    driver: Model3DAnalyzerDriverType = Field(..., description="Backend implementation used for 3D model analysis.")
