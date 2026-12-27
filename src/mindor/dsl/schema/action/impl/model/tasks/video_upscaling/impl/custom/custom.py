from typing import Union
from .real_esrgan import RealEsrganVideoUpscalingModelActionConfig
from .seedvr2 import SeedVR2VideoUpscalingModelActionConfig

CustomVideoUpscalingModelActionConfig = Union[
    RealEsrganVideoUpscalingModelActionConfig,
    SeedVR2VideoUpscalingModelActionConfig,
]
