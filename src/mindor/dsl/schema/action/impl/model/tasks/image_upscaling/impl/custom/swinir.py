from typing import Union
from pydantic import Field
from ..common import CommonImageUpscalingModelActionConfig, CommonImageUpscalingParamsConfig

class SwinIRImageUpscalingParamsConfig(CommonImageUpscalingParamsConfig):
    tile_size: Union[int, str] = Field(default=0, description="Tile size in pixels used to process large images; 0 disables tiling.")
    tile_overlap: Union[int, str] = Field(default=32, description="Overlap in pixels between adjacent tiles.")

class SwinIRImageUpscalingModelActionConfig(CommonImageUpscalingModelActionConfig):
    params: SwinIRImageUpscalingParamsConfig = Field(default_factory=SwinIRImageUpscalingParamsConfig)
