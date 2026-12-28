from typing import Any, Optional
from mindor.dsl.schema.component import Model3DAnalyzerComponentConfig, Model3DAnalyzerDriverType
from mindor.dsl.schema.action import ActionConfig
from mindor.core.machine.service import MachineService
from ...base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ...context import ComponentActionContext
from .base import Model3DAnalyzerDriver, Model3DAnalyzerDriverRegistry
import importlib

@register_component(ComponentType.MODEL_3D_ANALYZER)
class Model3DAnalyzerComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: Model3DAnalyzerComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

        self.driver: Model3DAnalyzerDriver = self._create_driver(self.config.driver)

    def _create_driver(self, driver: Model3DAnalyzerDriverType) -> Model3DAnalyzerDriver:
        try:
            if driver not in Model3DAnalyzerDriverRegistry:
                self._load_driver_module(driver)
            return Model3DAnalyzerDriverRegistry[driver](self, self.daemon)
        except KeyError:
            raise ValueError(f"Unsupported 3D model analyzer driver: {driver}")

    def _load_driver_module(self, driver: Model3DAnalyzerDriverType) -> None:
        driver_module = driver.value.replace("-", "_")

        try:
            importlib.import_module(f"mindor.core.component.services.model_3d_analyzer.drivers.{driver_module}")
        except ImportError as e:
            raise ValueError(f"Unsupported 3D model analyzer driver: {driver}") from e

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
