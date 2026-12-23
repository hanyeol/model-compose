from typing import Literal, Optional, List
from pydantic import BaseModel, Field, model_validator
from mindor.dsl.schema.action import AsteriskVoipChannelActionConfig, VoipChannelActionMethod
from .common import CommonVoipChannelComponentConfig, VoipChannelDriverType

class AsteriskManagerConfig(BaseModel):
    host: str = Field(default="127.0.0.1", description="Host of the Asterisk Manager Interface.")
    port: int = Field(default=5038, ge=1, le=65535, description="TCP port of the Asterisk Manager Interface.")
    username: str = Field(..., description="Manager account name.")
    password: str = Field(..., description="Manager account secret.")
    context: str = Field(default="model-compose-outbound", description="Dialplan context that connects an answered call to the voip-trigger listener.")

class AsteriskVoipChannelComponentConfig(CommonVoipChannelComponentConfig):
    driver: Literal[VoipChannelDriverType.ASTERISK]
    manager: Optional[AsteriskManagerConfig] = Field(default=None, description="Asterisk Manager Interface connection used to place calls; required by the `dial` method.")
    actions: List[AsteriskVoipChannelActionConfig] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_manager(self):
        if self.manager is None and any(action.method == VoipChannelActionMethod.DIAL for action in self.actions):
            raise ValueError("'manager' is required when an action uses method 'dial'.")
        return self
