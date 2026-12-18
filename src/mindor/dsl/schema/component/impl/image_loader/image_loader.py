from typing import Union, Annotated, Dict, Any
from pydantic import Field
from ..common import ComponentType, component_validator
from .impl import *

ImageLoaderComponentConfig = Annotated[
    Union[
        NativeImageLoaderComponentConfig,
    ],
    Field(discriminator="driver")
]

@component_validator(ComponentType.IMAGE_LOADER, mode="before")
def inflate_default_driver(values: Dict[str, Any]) -> None:
    if "driver" not in values:
        values["driver"] = ImageLoaderDriverType.NATIVE
