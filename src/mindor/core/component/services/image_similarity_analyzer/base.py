from typing import Type, Optional, Dict, List, Any
from abc import abstractmethod
from mindor.dsl.schema.component import ImageSimilarityAnalyzerComponentConfig, ImageSimilarityAnalyzerDriverType
from mindor.dsl.schema.action import ImageSimilarityAnalyzerActionConfig
from mindor.core.component.base import ComponentDriver
from ...context import ComponentActionContext

class ImageSimilarityAnalyzerDriver(ComponentDriver):
    config: ImageSimilarityAnalyzerComponentConfig

    async def run(self, action: ImageSimilarityAnalyzerActionConfig, context: ComponentActionContext) -> Any:
        return await self._run(action, context)

    @abstractmethod
    async def _run(self, action: ImageSimilarityAnalyzerActionConfig, context: ComponentActionContext) -> Any:
        pass

def register_image_similarity_analyzer_driver(driver: ImageSimilarityAnalyzerDriverType):
    def decorator(cls: Type[ImageSimilarityAnalyzerDriver]) -> Type[ImageSimilarityAnalyzerDriver]:
        ImageSimilarityAnalyzerDriverRegistry[driver] = cls
        return cls
    return decorator

ImageSimilarityAnalyzerDriverRegistry: Dict[ImageSimilarityAnalyzerDriverType, Type[ImageSimilarityAnalyzerDriver]] = {}
