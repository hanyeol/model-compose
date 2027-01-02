from typing import Literal, List
from pydantic import Field
from mindor.dsl.schema.action import ImageSimilarityAnalyzerActionConfig
from .common import CommonImageSimilarityAnalyzerComponentConfig, ImageSimilarityAnalyzerDriverType

class NativeImageSimilarityAnalyzerComponentConfig(CommonImageSimilarityAnalyzerComponentConfig):
    driver: Literal[ImageSimilarityAnalyzerDriverType.NATIVE]
    actions: List[ImageSimilarityAnalyzerActionConfig] = Field(default_factory=list)
