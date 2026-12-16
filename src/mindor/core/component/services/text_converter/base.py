from typing import Type, Dict, Any
from abc import abstractmethod
from mindor.dsl.schema.component import TextConverterComponentConfig, TextConverterDriverType
from mindor.dsl.schema.action import TextConverterActionConfig
from mindor.core.component.base import ComponentDriver
from ...context import ComponentActionContext

class TextConverterDriver(ComponentDriver):
    config: TextConverterComponentConfig

    async def run(self, action: TextConverterActionConfig, context: ComponentActionContext) -> Any:
        return await self._run(action, context)

    @abstractmethod
    async def _run(self, action: TextConverterActionConfig, context: ComponentActionContext) -> Any:
        pass

def register_text_converter_driver(driver: TextConverterDriverType):
    def decorator(cls: Type[TextConverterDriver]) -> Type[TextConverterDriver]:
        TextConverterDriverRegistry[driver] = cls
        return cls
    return decorator

TextConverterDriverRegistry: Dict[TextConverterDriverType, Type[TextConverterDriver]] = {}
