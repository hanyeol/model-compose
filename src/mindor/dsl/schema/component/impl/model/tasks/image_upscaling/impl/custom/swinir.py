from typing import Union, Optional, Literal, List
from pydantic import Field
from mindor.dsl.schema.action import SwinIRImageUpscalingModelActionConfig
from ..common import CommonImageUpscalingModelComponentConfig
from .common import ImageUpscalingModelFamily, SwinIRVariant
from ....common import ModelDriverType

class SwinIRImageUpscalingModelComponentConfig(CommonImageUpscalingModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[ImageUpscalingModelFamily.SWINIR]
    variant: SwinIRVariant = Field(default=SwinIRVariant.REAL_SR_LARGE, description="Official SwinIR variant whose architecture matches the checkpoint.")
    scale: Union[int, str] = Field(default=4, description="Upscaling factor; use 1 for denoise and JPEG restoration variants.")
    window_size: Optional[Union[int, str]] = Field(default=None, description="Override for the attention window size; defaults to the variant preset.")
    actions: List[SwinIRImageUpscalingModelActionConfig] = Field(default_factory=list, description="Actions this image upscaling component exposes to workflows.")
