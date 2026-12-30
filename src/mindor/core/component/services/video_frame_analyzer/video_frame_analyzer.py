from typing import Any, Optional
from mindor.dsl.schema.component import VideoFrameAnalyzerComponentConfig, VideoFrameAnalyzerDriverType
from mindor.dsl.schema.action import ActionConfig
from mindor.core.machine.service import MachineService
from ...base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ...context import ComponentActionContext
from .base import VideoFrameAnalyzerDriver, VideoFrameAnalyzerDriverRegistry
import importlib

@register_component(ComponentType.VIDEO_FRAME_ANALYZER)
class VideoFrameAnalyzerComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: VideoFrameAnalyzerComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

        self.driver: VideoFrameAnalyzerDriver = self._create_driver(self.config.driver)

    def _create_driver(self, driver: VideoFrameAnalyzerDriverType) -> VideoFrameAnalyzerDriver:
        try:
            if driver not in VideoFrameAnalyzerDriverRegistry:
                self._load_driver_module(driver)
            return VideoFrameAnalyzerDriverRegistry[driver](self, self.daemon)
        except KeyError:
            raise ValueError(f"Unsupported video frame analyzer driver: {driver}")

    def _load_driver_module(self, driver: VideoFrameAnalyzerDriverType) -> None:
        """Import the module that registers the given video frame analyzer driver.

        Convention: a driver "foo-bar" (VideoFrameAnalyzerDriverType.value) maps to
        mindor.core.component.services.video_frame_analyzer.drivers.foo_bar —
        either a single-file module (foo_bar.py) or a package (foo_bar/__init__.py).
        Importing the module triggers its @register_video_frame_analyzer_driver
        decorator, populating VideoFrameAnalyzerDriverRegistry.
        """
        driver_module = driver.value.replace("-", "_")

        try:
            importlib.import_module(f"mindor.core.component.services.video_frame_analyzer.drivers.{driver_module}")
        except ImportError as e:
            raise ValueError(f"Unsupported video frame analyzer driver: {driver}") from e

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
