from typing import Type, Optional, Dict, List, Any
from abc import abstractmethod
from mindor.dsl.schema.system import SystemConfig
from mindor.dsl.schema.system.impl.types import SystemType
from mindor.core.foundation.async_service import AsyncService

class SystemService(AsyncService):
    def __init__(self, id: str, config: SystemConfig, daemon: bool):
        super().__init__(daemon)

        self.id: str = id
        self.config: SystemConfig = config

    async def start(self, background: bool = False) -> None:
        await super().start(background)

        await self.wait_until_ready()

def register_system(type: SystemType):
    def decorator(cls: Type[SystemService]) -> Type[SystemService]:
        SystemRegistry[type] = cls
        return cls
    return decorator

SystemRegistry: Dict[SystemType, Type[SystemService]] = {}
