from typing import Literal
from enum import Enum
from pydantic import Field
from ...common import CommonComponentConfig, ComponentType

class ImageLoaderDriverType(str, Enum):
    NATIVE = "native"

class CommonImageLoaderComponentConfig(CommonComponentConfig):
    type: Literal[ComponentType.IMAGE_LOADER]
    driver: ImageLoaderDriverType = Field(..., description="Backend implementation used for image loading.")
