from typing import Union, Annotated
from pydantic import Field
from .impl import *

Model3DRiggingModelComponentConfig = Annotated[
    Union[
        CustomModel3DRiggingModelComponentConfig,
    ],
    Field(discriminator="driver")
]
