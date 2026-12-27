from typing import Literal, Optional, List
from enum import Enum
from pydantic import Field
from mindor.dsl.schema.action import ImageTextScoringModelActionConfig
from .common import CommonImageTextScoringModelComponentConfig
from ...common import ModelDriverType

class HuggingfaceImageTextScoringModelArchitecture(str, Enum):
    CLIP     = "clip"
    SIGLIP   = "siglip"
    QWEN3_VL = "qwen3-vl"

class HuggingfaceImageTextScoringModelComponentConfig(CommonImageTextScoringModelComponentConfig):
    driver: Literal[ModelDriverType.HUGGINGFACE]
    architecture: HuggingfaceImageTextScoringModelArchitecture = Field(..., description="Image-text scoring model architecture.")
    question: Optional[str] = Field(default=None, description="Yes/no question template for VLM-based scoring; must contain the '{text}' placeholder.")
    max_pixel_count: Optional[int] = Field(default=None, description="Maximum pixel count passed to the VLM processor to bound image resolution.")
    actions: List[ImageTextScoringModelActionConfig] = Field(default_factory=list, description="Actions this image-text scoring component exposes to workflows.")
