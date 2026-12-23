from typing import Union, Dict, Annotated, Any
from pydantic import Field
from ..common import ComponentType, component_validator
from .impl import *

VoipChannelComponentConfig = Annotated[
    Union[
        AsteriskVoipChannelComponentConfig,
    ],
    Field(discriminator="driver")
]

@component_validator(ComponentType.VOIP_CHANNEL, mode="before")
def inflate_default_driver(values: Dict[str, Any]) -> None:
    if "driver" not in values:
        values["driver"] = VoipChannelDriverType.ASTERISK
