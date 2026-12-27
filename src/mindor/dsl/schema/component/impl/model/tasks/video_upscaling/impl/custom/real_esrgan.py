from typing import Union, Literal, List
from pydantic import Field
from mindor.dsl.schema.action import RealEsrganVideoUpscalingModelActionConfig
from ..common import CommonVideoUpscalingModelComponentConfig
from .common import VideoUpscalingModelFamily
from ....common import ModelDriverType

class RealEsrganVideoUpscalingModelComponentConfig(CommonVideoUpscalingModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[VideoUpscalingModelFamily.REAL_ESRGAN]
    scale: Union[int, str] = Field(default=2, description="Multiplier applied to output resolution.")
    actions: List[RealEsrganVideoUpscalingModelActionConfig] = Field(default_factory=list, description="Actions this video upscaling component exposes to workflows.")
