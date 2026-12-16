from typing import Type, Optional, Dict, List, Any
from abc import abstractmethod
from mindor.dsl.schema.component import TextProcessorComponentConfig, TextProcessorDriverType
from mindor.dsl.schema.action import TextProcessorActionConfig
from mindor.core.component.base import ComponentDriver
from ...context import ComponentActionContext

class TextProcessorDriver(ComponentDriver):
    config: TextProcessorComponentConfig

    async def run(self, action: TextProcessorActionConfig, context: ComponentActionContext) -> Any:
        return await self._run(action, context)

    @abstractmethod
    async def _run(self, action: TextProcessorActionConfig, context: ComponentActionContext) -> Any:
        pass

def register_text_processor_driver(driver: TextProcessorDriverType):
    def decorator(cls: Type[TextProcessorDriver]) -> Type[TextProcessorDriver]:
        TextProcessorDriverRegistry[driver] = cls
        return cls
    return decorator

TextProcessorDriverRegistry: Dict[TextProcessorDriverType, Type[TextProcessorDriver]] = {}
