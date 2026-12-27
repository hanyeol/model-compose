from typing import Union, Annotated
from pydantic import Field
from .gnm import GNMFaceMeshRecoveryModelComponentConfig

CustomFaceMeshRecoveryModelComponentConfig = Annotated[
    Union[
        GNMFaceMeshRecoveryModelComponentConfig,
    ],
    Field(discriminator="family")
]
