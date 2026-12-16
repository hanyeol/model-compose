from typing import Type, Dict, Any
from abc import abstractmethod
from mindor.dsl.schema.component import MusicRendererComponentConfig, MusicRendererDriverType
from mindor.dsl.schema.action import MusicRendererActionConfig
from mindor.core.component.base import ComponentDriver
from ...context import ComponentActionContext

class MusicRendererDriver(ComponentDriver):
    config: MusicRendererComponentConfig

    async def run(self, action: MusicRendererActionConfig, context: ComponentActionContext) -> Any:
        return await self._run(action, context)

    @abstractmethod
    async def _run(self, action: MusicRendererActionConfig, context: ComponentActionContext) -> Any:
        pass

def register_music_renderer_driver(driver: MusicRendererDriverType):
    def decorator(cls: Type[MusicRendererDriver]) -> Type[MusicRendererDriver]:
        MusicRendererDriverRegistry[driver] = cls
        return cls
    return decorator

MusicRendererDriverRegistry: Dict[MusicRendererDriverType, Type[MusicRendererDriver]] = {}
