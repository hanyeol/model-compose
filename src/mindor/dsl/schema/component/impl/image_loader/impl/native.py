from typing import Literal, List
from pydantic import Field
from mindor.dsl.schema.action import NativeImageLoaderActionConfig
from .common import CommonImageLoaderComponentConfig, ImageLoaderDriverType

class NativeImageLoaderComponentConfig(CommonImageLoaderComponentConfig):
    driver: Literal[ImageLoaderDriverType.NATIVE]
    actions: List[NativeImageLoaderActionConfig] = Field(default_factory=list)
