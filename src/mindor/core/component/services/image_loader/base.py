from typing import Type, Dict, Any
from abc import abstractmethod
from mindor.dsl.schema.component import ImageLoaderComponentConfig, ImageLoaderDriverType
from mindor.dsl.schema.action import ImageLoaderActionConfig
from mindor.core.component.base import ComponentDriver
from ...context import ComponentActionContext

class ImageLoaderDriver(ComponentDriver):
    config: ImageLoaderComponentConfig

    async def run(self, action: ImageLoaderActionConfig, context: ComponentActionContext) -> Any:
        return await self._run(action, context)

    @abstractmethod
    async def _run(self, action: ImageLoaderActionConfig, context: ComponentActionContext) -> Any:
        pass

def register_image_loader_driver(driver: ImageLoaderDriverType):
    def decorator(cls: Type[ImageLoaderDriver]) -> Type[ImageLoaderDriver]:
        ImageLoaderDriverRegistry[driver] = cls
        return cls
    return decorator

ImageLoaderDriverRegistry: Dict[ImageLoaderDriverType, Type[ImageLoaderDriver]] = {}
