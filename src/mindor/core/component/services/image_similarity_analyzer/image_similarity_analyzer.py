from typing import Any, Optional
from mindor.dsl.schema.component import ImageSimilarityAnalyzerComponentConfig, ImageSimilarityAnalyzerDriverType
from mindor.dsl.schema.action import ActionConfig
from mindor.core.machine.service import MachineService
from ...base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ...context import ComponentActionContext
from .base import ImageSimilarityAnalyzerDriver, ImageSimilarityAnalyzerDriverRegistry
import importlib

@register_component(ComponentType.IMAGE_SIMILARITY_ANALYZER)
class ImageSimilarityAnalyzerComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: ImageSimilarityAnalyzerComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

        self.driver: ImageSimilarityAnalyzerDriver = self._create_driver(self.config.driver)

    def _create_driver(self, driver: ImageSimilarityAnalyzerDriverType) -> ImageSimilarityAnalyzerDriver:
        try:
            if driver not in ImageSimilarityAnalyzerDriverRegistry:
                self._load_driver_module(driver)
            return ImageSimilarityAnalyzerDriverRegistry[driver](self, self.daemon)
        except KeyError:
            raise ValueError(f"Unsupported image similarity analyzer driver: {driver}")

    def _load_driver_module(self, driver: ImageSimilarityAnalyzerDriverType) -> None:
        """Import the module that registers the given image similarity analyzer driver.

        Convention: a driver "foo-bar" (ImageSimilarityAnalyzerDriverType.value) maps to
        mindor.core.component.services.image_similarity_analyzer.drivers.foo_bar —
        either a single-file module (foo_bar.py) or a package (foo_bar/__init__.py).
        Importing the module triggers its @register_image_similarity_analyzer_driver
        decorator, populating ImageSimilarityAnalyzerDriverRegistry.
        """
        driver_module = driver.value.replace("-", "_")

        try:
            importlib.import_module(f"mindor.core.component.services.image_similarity_analyzer.drivers.{driver_module}")
        except ImportError as e:
            raise ValueError(f"Unsupported image similarity analyzer driver: {driver}") from e

    async def _setup(self) -> None:
        await self.driver.setup()

    async def _teardown(self) -> None:
        await self.driver.teardown()

    async def _start(self) -> None:
        await self.driver.start()

        await super()._start()

    async def _stop(self) -> None:
        await super()._stop()

        await self.driver.stop()

    async def _run(self, action: ActionConfig, context: ComponentActionContext) -> Any:
        return await self.driver.run(action, context)
