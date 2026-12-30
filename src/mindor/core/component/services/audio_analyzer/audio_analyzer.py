from typing import Any, Optional
from mindor.dsl.schema.component import AudioAnalyzerComponentConfig, AudioAnalyzerDriverType
from mindor.dsl.schema.action import ActionConfig
from mindor.core.machine.service import MachineService
from ...base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ...context import ComponentActionContext
from .base import AudioAnalyzerDriver, AudioAnalyzerDriverRegistry
import importlib

@register_component(ComponentType.AUDIO_ANALYZER)
class AudioAnalyzerComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: AudioAnalyzerComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

        self.driver: AudioAnalyzerDriver = self._create_driver(self.config.driver)

    def _create_driver(self, driver: AudioAnalyzerDriverType) -> AudioAnalyzerDriver:
        try:
            if driver not in AudioAnalyzerDriverRegistry:
                self._load_driver_module(driver)
            return AudioAnalyzerDriverRegistry[driver](self, self.daemon)
        except KeyError:
            raise ValueError(f"Unsupported audio analyzer driver: {driver}")

    def _load_driver_module(self, driver: AudioAnalyzerDriverType) -> None:
        """Import the module that registers the given audio analyzer driver.

        Convention: a driver "foo-bar" (AudioAnalyzerDriverType.value) maps to
        mindor.core.component.services.audio_analyzer.drivers.foo_bar —
        either a single-file module (foo_bar.py) or a package (foo_bar/__init__.py).
        Importing the module triggers its @register_audio_analyzer_driver
        decorator, populating AudioAnalyzerDriverRegistry.
        """
        driver_module = driver.value.replace("-", "_")

        try:
            importlib.import_module(f"mindor.core.component.services.audio_analyzer.drivers.{driver_module}")
        except ImportError as e:
            raise ValueError(f"Unsupported audio analyzer driver: {driver}") from e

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
