from typing import Union, Literal, Optional, List
from enum import Enum
from pydantic import Field
from ...common import CommonActionConfig

class VoipChannelActionMethod(str, Enum):
    DIAL    = "dial"
    ANSWER  = "answer"
    RECEIVE = "receive"
    SEND    = "send"
    FLUSH   = "flush"
    HANGUP  = "hangup"

class CommonVoipChannelActionConfig(CommonActionConfig):
    method: VoipChannelActionMethod = Field(..., description="Call operation this action performs.")

class VoipChannelDialActionConfig(CommonVoipChannelActionConfig):
    method: Literal[VoipChannelActionMethod.DIAL]
    to: str = Field(..., description="Who to call, in the form the driver expects.")
    caller_id: Optional[str] = Field(default=None, description="Number shown to the called party; most carriers accept only numbers assigned to the account.")
    timeout: Union[str, int, float] = Field(default="30s", description="How long to let the phone ring before giving up.")
    hangup_on_finish: Union[bool, str] = Field(default=True, description="Whether the call is hung up when the workflow that placed it finishes.")

class CommonVoipChannelCallActionConfig(CommonVoipChannelActionConfig):
    call: str = Field(..., description="ID of the live call this action operates on.")

class VoipChannelAnswerActionConfig(CommonVoipChannelCallActionConfig):
    method: Literal[VoipChannelActionMethod.ANSWER]

class VoipChannelReceiveActionConfig(CommonVoipChannelCallActionConfig):
    method: Literal[VoipChannelActionMethod.RECEIVE]

class VoipChannelSendActionConfig(CommonVoipChannelCallActionConfig):
    method: Literal[VoipChannelActionMethod.SEND]
    audio: Union[str, List[str]] = Field(..., description="Audio played to the caller, or a list or stream of audios played back-to-back.")
    wait_for_finish: Union[bool, str] = Field(default=True, description="Whether the action waits until the caller has heard all of the audio before returning.")

class VoipChannelFlushActionConfig(CommonVoipChannelCallActionConfig):
    method: Literal[VoipChannelActionMethod.FLUSH]

class VoipChannelHangupActionConfig(CommonVoipChannelCallActionConfig):
    method: Literal[VoipChannelActionMethod.HANGUP]
