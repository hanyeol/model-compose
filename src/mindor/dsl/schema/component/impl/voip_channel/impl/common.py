from typing import Literal
from enum import Enum
from pydantic import Field, model_validator
from mindor.dsl.schema.runtime import RuntimeType
from ...common import CommonComponentConfig, ComponentType

class VoipChannelDriverType(str, Enum):
    ASTERISK = "asterisk"

class CommonVoipChannelComponentConfig(CommonComponentConfig):
    type: Literal[ComponentType.VOIP_CHANNEL]
    driver: VoipChannelDriverType = Field(..., description="Telephony backend that carries the call.")

    @model_validator(mode="after")
    def validate_runtime(self):
        # The call's connection is held by the voip-trigger listener in the
        # controller process, so an isolated worker could never reach it.
        if self.runtime.type != RuntimeType.NATIVE:
            raise ValueError("'voip-channel' supports only the 'native' runtime.")
        return self
