from typing import Literal
from enum import Enum
from pydantic import Field
from ...common import CommonComponentConfig, ComponentType

class ImageSimilarityAnalyzerDriverType(str, Enum):
    NATIVE = "native"

class CommonImageSimilarityAnalyzerComponentConfig(CommonComponentConfig):
    type: Literal[ComponentType.IMAGE_SIMILARITY_ANALYZER]
    driver: ImageSimilarityAnalyzerDriverType = Field(..., description="Backend implementation used for image similarity analysis.")
