from typing import Union, Annotated
from pydantic import Field
from .impl import *

ObjectDetectionModelComponentConfig = Annotated[
    Union[
        HuggingfaceObjectDetectionModelComponentConfig,
        CustomObjectDetectionModelComponentConfig,
    ],
    Field(discriminator="driver")
]
