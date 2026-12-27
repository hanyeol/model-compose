from typing import Literal, Optional, Dict, Any
from enum import Enum
from pydantic import Field, model_validator
from .common import ListenerType, CommonListenerConfig

class VoipTriggerDriverType(str, Enum):
    ASTERISK = "asterisk"

class VoipTriggerListenerConfig(CommonListenerConfig):
    type: Literal[ListenerType.VOIP_TRIGGER]
    driver: VoipTriggerDriverType = Field(default=VoipTriggerDriverType.ASTERISK, description="Telephony backend that delivers incoming calls.")
    host: str = Field(default="127.0.0.1", description="Host address the call media WebSocket server binds to.")
    port: int = Field(default=8092, ge=1, le=65535, description="TCP port the call media WebSocket server listens on.")
    path: str = Field(default="/", description="URL path the telephony backend connects to.")
    username: Optional[str] = Field(default=None, description="Username the telephony backend must present; set together with `password`.")
    password: Optional[str] = Field(default=None, description="Password the telephony backend must present; set together with `username`.")
    auto_answer: bool = Field(default=True, description="Whether calls are answered on arrival; when false, ring until a workflow answers.")
    hangup_on_finish: bool = Field(default=True, description="Whether the call is hung up when the workflow it triggered finishes.")
    max_concurrent_count: int = Field(default=0, ge=0, description="Maximum concurrent calls accepted; 0 is unbounded.")
    workflow: Optional[str] = Field(default=None, description="ID of the workflow executed for each incoming call; unset refuses incoming calls.")
    input: Optional[Dict[str, Any]] = Field(default=None, description="Workflow input mapped from the incoming call; defaults to the call ID and numbers.")

    @model_validator(mode="after")
    def validate_credentials(self):
        if (self.username is None) != (self.password is None):
            raise ValueError("'username' and 'password' must be set together.")
        return self
