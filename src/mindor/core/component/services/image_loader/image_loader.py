from typing import Any, Optional
from mindor.dsl.schema.component import ImageLoaderComponentConfig, ImageLoaderDriverType
from mindor.dsl.schema.action import ActionConfig
from mindor.core.machine.service import MachineService
from ...base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ...context import ComponentActionContext
from .base import ImageLoaderDriver, ImageLoaderDriverRegistry
import importlib

@register_component(ComponentType.IMAGE_LOADER)
class ImageLoaderComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: ImageLoaderComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

        self.driver: ImageLoaderDriver = self._create_driver(self.config.driver)

    def _create_driver(self, driver: ImageLoaderDriverType) -> ImageLoaderDriver:
        try:
            if driver not in ImageLoaderDriverRegistry:
                self._load_driver_module(driver)
            return ImageLoaderDriverRegistry[driver](self, self.daemon)
        except KeyError:
            raise ValueError(f"Unsupported image loader driver: {driver}")

    def _load_driver_module(self, driver: ImageLoaderDriverType) -> None:
        """Import the driver module so its @register_image_loader_driver decorator fires."""
        driver_module = driver.value.replace("-", "_")

        try:
            importlib.import_module(f"mindor.core.component.services.image_loader.drivers.{driver_module}")
        except ImportError as e:
            raise ValueError(f"Unsupported image loader driver: {driver}") from e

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
