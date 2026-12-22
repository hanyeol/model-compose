from typing import Union, Annotated
from pydantic import Field
from .real_esrgan import RealEsrganVideoUpscalingModelComponentConfig
from .seedvr2 import SeedVR2VideoUpscalingModelComponentConfig

CustomVideoUpscalingModelComponentConfig = Annotated[
    Union[
        RealEsrganVideoUpscalingModelComponentConfig,
        SeedVR2VideoUpscalingModelComponentConfig,
    ],
    Field(discriminator="family")
]
