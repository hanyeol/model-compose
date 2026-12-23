from typing import Type, Dict, Any
from abc import abstractmethod
from mindor.dsl.schema.component import VoipChannelComponentConfig, VoipChannelDriverType
from mindor.dsl.schema.action import VoipChannelActionConfig
from mindor.core.component.base import ComponentDriver
from ...context import ComponentActionContext

class VoipChannelDriver(ComponentDriver):
    config: VoipChannelComponentConfig

    async def run(self, action: VoipChannelActionConfig, context: ComponentActionContext) -> Any:
        return await self._run(action, context)

    @abstractmethod
    async def _run(self, action: VoipChannelActionConfig, context: ComponentActionContext) -> Any:
        pass

def register_voip_channel_driver(driver: VoipChannelDriverType):
    def decorator(cls: Type[VoipChannelDriver]) -> Type[VoipChannelDriver]:
        VoipChannelDriverRegistry[driver] = cls
        return cls
    return decorator

VoipChannelDriverRegistry: Dict[VoipChannelDriverType, Type[VoipChannelDriver]] = {}
