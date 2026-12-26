from typing import Literal, List
from enum import Enum
from pydantic import Field
from mindor.dsl.schema.action import HuggingfaceObjectDetectionModelActionConfig
from .common import CommonObjectDetectionModelComponentConfig
from ...common import ModelDriverType

class HuggingfaceObjectDetectionModelArchitecture(str, Enum):
    OWLV2          = "owlv2"
    OWLVIT         = "owlvit"
    GROUNDING_DINO = "grounding-dino"

class HuggingfaceObjectDetectionModelComponentConfig(CommonObjectDetectionModelComponentConfig):
    driver: Literal[ModelDriverType.HUGGINGFACE]
    architecture: HuggingfaceObjectDetectionModelArchitecture = Field(..., description="Open-vocabulary detector architecture family.")
    actions: List[HuggingfaceObjectDetectionModelActionConfig] = Field(default_factory=list, description="Actions this object detection component exposes to workflows.")
