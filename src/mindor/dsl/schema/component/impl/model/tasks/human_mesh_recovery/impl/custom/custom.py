from typing import Union, Annotated
from pydantic import Field
from .hmr2 import HMR2HumanMeshRecoveryModelComponentConfig
from .gvhmr import GVHMRHumanMeshRecoveryModelComponentConfig
from .gem_x import GemXHumanMeshRecoveryModelComponentConfig

CustomHumanMeshRecoveryModelComponentConfig = Annotated[
    Union[
        HMR2HumanMeshRecoveryModelComponentConfig,
        GVHMRHumanMeshRecoveryModelComponentConfig,
        GemXHumanMeshRecoveryModelComponentConfig,
    ],
    Field(discriminator="family")
]
