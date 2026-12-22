from typing import Union, Annotated
from pydantic import Field
from .impl import *

FaceMeshRecoveryModelComponentConfig = Annotated[
    Union[
        CustomFaceMeshRecoveryModelComponentConfig,
    ],
    Field(discriminator="driver")
]
