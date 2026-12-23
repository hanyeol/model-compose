from __future__ import annotations

from typing import Optional, Union, List, Tuple, Any
from mindor.dsl.schema.component import VoipChannelDriverType
from mindor.dsl.schema.action import VoipChannelActionConfig
from mindor.core.foundation.voip.call import VoipCall
from mindor.core.foundation.voip.backends.asterisk.manager import AsteriskManager
from mindor.core.listener.services.voip_trigger import VoipTriggerListener
from ..base import VoipChannelDriver, register_voip_channel_driver
from ..base import ComponentActionContext
from .common import VoipChannelAction
import asyncio, ulid

# From the callee picking up to Asterisk opening the call's audio connection.
_CONNECT_TIMEOUT = 5.0

class AsteriskVoipChannelAction(VoipChannelAction):
    async def _dial(self, to: str, caller_id: Optional[str], timeout: float) -> Tuple[str, Optional[VoipCall]]:
        config = self.owner.config.manager
        dial_id = str(ulid.ulid())
        connected = VoipTriggerListener.get_dial_registry().open(dial_id)

        try:
            async with AsteriskManager(config.host, config.port, config.username, config.password) as manager:
                status = await manager.dial(to, config.context, dial_id, timeout, caller_id)

            if status != "answered":
                return status, None

            try:
                call = await asyncio.wait_for(connected, _CONNECT_TIMEOUT)
            except asyncio.TimeoutError:
                raise RuntimeError(
                    "The call was answered but its audio never arrived; check that a voip-trigger listener "
                    f"is running and that the dialplan context {config.context!r} connects to it"
                )

            call.caller, call.callee = caller_id, to

            return status, call
        finally:
            VoipTriggerListener.get_dial_registry().close(dial_id)

@register_voip_channel_driver(VoipChannelDriverType.ASTERISK)
class AsteriskVoipChannelDriver(VoipChannelDriver):
    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "numpy", "soxr" ]

    async def _run(self, action: VoipChannelActionConfig, context: ComponentActionContext) -> Any:
        return await AsteriskVoipChannelAction(self.owner, action).run(context)
