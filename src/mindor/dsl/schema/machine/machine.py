from typing import Union, Annotated
from pydantic import Field
from .impl import *

MachineConfig = Annotated[
    Union[
        GenericMachineConfig,
        RunPodMachineConfig,
        VastaiMachineConfig,
    ],
    Field(discriminator="type")
]
