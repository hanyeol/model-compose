from typing import Union, Annotated
from pydantic import Field
from .common import (
    VoipChannelDialActionConfig,
    VoipChannelAnswerActionConfig,
    VoipChannelReceiveActionConfig,
    VoipChannelSendActionConfig,
    VoipChannelFlushActionConfig,
    VoipChannelHangupActionConfig,
)

AsteriskVoipChannelActionConfig = Annotated[
    Union[
        VoipChannelDialActionConfig,
        VoipChannelAnswerActionConfig,
        VoipChannelReceiveActionConfig,
        VoipChannelSendActionConfig,
        VoipChannelFlushActionConfig,
        VoipChannelHangupActionConfig,
    ],
    Field(discriminator="method")
]
