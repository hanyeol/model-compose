from typing import Literal, List
from pydantic import Field
from mindor.dsl.schema.action import NativeModel3DAnalyzerActionConfig
from .common import CommonModel3DAnalyzerComponentConfig, Model3DAnalyzerDriverType

class NativeModel3DAnalyzerComponentConfig(CommonModel3DAnalyzerComponentConfig):
    driver: Literal[Model3DAnalyzerDriverType.NATIVE]
    actions: List[NativeModel3DAnalyzerActionConfig] = Field(default_factory=list)
