from typing import Union, Optional
from enum import Enum
from pydantic import Field
from ..common import CommonImageTo3DParamsConfig, CommonImageTo3DModelActionConfig

class IdolMode(str, Enum):
    SYNTHETIC = "synthetic"
    REAL      = "real"

class IdolImageTo3DParamsConfig(CommonImageTo3DParamsConfig):
    mode: Union[IdolMode, str] = Field(default=IdolMode.SYNTHETIC, description="Input kind: `synthetic` (renders, generated images; tight crop) or `real` (photos; wider crop).")
    steps: Union[int, str] = Field(default=50, description="Flow-matching sampler steps.")
    cfg_strength: Union[float, str] = Field(default=3.0, description="Classifier-free guidance strength; <= 1.0 disables CFG.")
    rescale_t: Union[float, str] = Field(default=3.0, description="Flow-matching timestep schedule shift; 1.0 is uniform.")
    num_gaussians: Union[int, str] = Field(default=262144, description="Target Gaussian count; 32768 to 1048576, rounded down to a multiple of 32.")
    crop_margin: Optional[Union[float, str]] = Field(default=None, description="Crop margin override around the preprocessed subject; overrides the `mode` default.")

class IdolImageTo3DModelActionConfig(CommonImageTo3DModelActionConfig):
    params: IdolImageTo3DParamsConfig = Field(default_factory=IdolImageTo3DParamsConfig, description="Idol generation parameters.")
