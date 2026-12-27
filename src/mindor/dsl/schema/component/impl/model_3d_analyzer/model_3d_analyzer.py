from typing import Union, Dict, Annotated, Any
from pydantic import Field
from ..common import ComponentType, component_validator
from .impl import *

Model3DAnalyzerComponentConfig = Annotated[
    Union[
        NativeModel3DAnalyzerComponentConfig,
    ],
    Field(discriminator="driver")
]

@component_validator(ComponentType.MODEL_3D_ANALYZER, mode="before")
def inflate_default_driver(values: Dict[str, Any]) -> None:
    if "driver" not in values:
        values["driver"] = Model3DAnalyzerDriverType.NATIVE
