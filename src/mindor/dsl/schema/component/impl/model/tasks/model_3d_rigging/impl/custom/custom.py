from typing import Union, Annotated
from pydantic import Field
from .unirig import UniRigModel3DRiggingModelComponentConfig

CustomModel3DRiggingModelComponentConfig = Annotated[
    Union[
        UniRigModel3DRiggingModelComponentConfig,
    ],
    Field(discriminator="family")
]
