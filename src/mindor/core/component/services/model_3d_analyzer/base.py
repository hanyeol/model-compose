from typing import Type, Dict, Any
from abc import abstractmethod
from mindor.dsl.schema.component import Model3DAnalyzerComponentConfig, Model3DAnalyzerDriverType
from mindor.dsl.schema.action import Model3DAnalyzerActionConfig
from mindor.core.component.base import ComponentDriver
from ...context import ComponentActionContext

class Model3DAnalyzerDriver(ComponentDriver):
    config: Model3DAnalyzerComponentConfig

    async def run(self, action: Model3DAnalyzerActionConfig, context: ComponentActionContext) -> Any:
        return await self._run(action, context)

    @abstractmethod
    async def _run(self, action: Model3DAnalyzerActionConfig, context: ComponentActionContext) -> Any:
        pass

def register_model_3d_analyzer_driver(driver: Model3DAnalyzerDriverType):
    def decorator(cls: Type[Model3DAnalyzerDriver]) -> Type[Model3DAnalyzerDriver]:
        Model3DAnalyzerDriverRegistry[driver] = cls
        return cls
    return decorator

Model3DAnalyzerDriverRegistry: Dict[Model3DAnalyzerDriverType, Type[Model3DAnalyzerDriver]] = {}
