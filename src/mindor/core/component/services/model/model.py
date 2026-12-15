from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Any, Optional
from enum import Enum
from mindor.dsl.schema.component import ModelComponentConfig, ModelTaskType, ModelDriverType
from mindor.dsl.schema.action import ActionConfig, ModelActionConfig
from mindor.dsl.schema.component.impl.model.tasks.common import OnDemandConfig, ModelDemandsSpec
from mindor.core.foundation.variable.time import parse_time
from mindor.core.logger import logging
from ...action.base import ComponentAction
from ...base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ...context import ComponentActionContext
from .base import ModelTaskDriver, ModelTaskDriverRegistry
import asyncio, importlib

if TYPE_CHECKING:
    from .residency import ModelResidencyManager

class ModelComponentState(str, Enum):
    UNLOADED  = "unloaded"
    LOADING   = "loading"
    READY     = "ready"
    IN_USE    = "in_use"
    IDLE      = "idle"
    UNLOADING = "unloading"
    ERROR     = "error"

class ModelAction(ComponentAction):
    config: ModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: ModelActionConfig,
        driver: ModelTaskDriver
    ):
        super().__init__(owner, config)

        self.driver: ModelTaskDriver = driver

    async def run(self, context: ComponentActionContext) -> Any:
        return await self.driver.run(self.config, context)

@register_component(ComponentType.MODEL)
class ModelComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: ModelComponentConfig,
        global_configs: ComponentGlobalConfigs,
        daemon: bool
    ):
        super().__init__(id, config, global_configs, daemon)

        self.driver: ModelTaskDriver = self._create_driver(self.config.task, self.config.driver)

        if isinstance(self.config.on_demand, OnDemandConfig):
            self._on_demand: Optional[OnDemandConfig] = self.config.on_demand
            self._idle_timeout: float = parse_time(self._on_demand.idle_timeout)
        else:
            self._on_demand: Optional[OnDemandConfig] = None
            self._idle_timeout: float = 0.0

        self._model_state: ModelComponentState = ModelComponentState.UNLOADED
        self._model_in_use_count: int = 0
        self._last_used_time: Optional[float] = None

        self._state_lock: asyncio.Lock = asyncio.Lock()
        self._lifecycle_lock: asyncio.Lock = asyncio.Lock()

        self._residency_manager: Optional[ModelResidencyManager] = None

        self._idle_timer_task: Optional[asyncio.Task] = None
        self._stopping: bool = False

    @property
    def model_state(self) -> ModelComponentState:
        return self._model_state

    @property
    def demands(self) -> Optional[ModelDemandsSpec]:
        return self.config.demands

    @property
    def on_demand_config(self) -> Optional[OnDemandConfig]:
        return self._on_demand

    @property
    def model_in_use_count(self) -> int:
        return self._model_in_use_count

    @property
    def last_used_time(self) -> Optional[float]:
        return self._last_used_time

    def _create_driver(self, type: ModelTaskType, driver: ModelDriverType) -> ModelTaskDriver:
        try:
            if type not in ModelTaskDriverRegistry or driver not in ModelTaskDriverRegistry[type]:
                self._load_task_module(type, driver)
            return ModelTaskDriverRegistry[type][driver](self, self.daemon)
        except KeyError:
            raise ValueError(f"Unsupported model task type: {type} on {driver}")

    def _load_task_module(self, task: ModelTaskType, driver: ModelDriverType) -> None:
        """Import the module that registers the given model task and driver.

        Convention: a task "foo-bar" (ModelTaskType.value) with driver "baz-qux"
        (ModelDriverType.value) maps to mindor.core.component.services.model.tasks.foo_bar.baz_qux
        — either a single-file module (baz_qux.py) or a package (baz_qux/__init__.py).
        Importing the module triggers its @register_model_task_driver decorator,
        populating ModelTaskDriverRegistry.
        """
        task_module = task.value.replace("-", "_")
        driver_module = driver.value.replace("-", "_")

        try:
            importlib.import_module(f"mindor.core.component.services.model.tasks.{task_module}.{driver_module}")
        except ImportError as e:
            raise ValueError(f"Unsupported model task type: {task} on {driver}") from e

    async def _setup(self) -> None:
        await self.driver.setup()

    async def _teardown(self) -> None:
        await self.driver.teardown()

    async def _start(self) -> None:
        await self.driver.start()

        self._stopping = False

        if self.config.preload:
            await self.driver.load_model()
            if self._on_demand is not None and self._idle_timeout > 0:
                self._schedule_idle_timer(self._idle_timeout)
        else:
            logging.info(f"Component '{self.id}': model will be loaded on demand")

        await super()._start()

    async def _stop(self) -> None:
        self._stopping = True

        task = self._idle_timer_task
        self._idle_timer_task = None

        if task is not None and not task.done():
            task.cancel()

            try:
                await task
            except BaseException:
                pass

        await super()._stop()

        if self.driver.model_loaded:
            await self.driver.unload_model()

        await self.driver.stop()

    async def _run(self, action: ActionConfig, context: ComponentActionContext) -> Any:
        return await ModelAction(
            self,
            action,
            self.driver
        ).run(context)

    def _on_action_count_changed(self, count: int) -> None:
        if self._on_demand is None or self._stopping:
            return

        if self._idle_timer_task is not None:
            self._cancel_idle_timer()

        if count == 0 and self.driver.model_loaded and self._idle_timeout > 0:
            self._schedule_idle_timer(self._idle_timeout)

    def _schedule_idle_timer(self, timeout: float) -> None:
        self._idle_timer_task = asyncio.create_task(
            self._idle_timer_callback(timeout),
            name=f"model-idle-timer:{self.id}",
        )

    def _cancel_idle_timer(self) -> None:
        task = self._idle_timer_task
        self._idle_timer_task = None

        if task is not None and not task.done():
            task.cancel()

    async def _idle_timer_callback(self, timeout: float) -> None:
        try:
            await asyncio.sleep(timeout)
        except asyncio.CancelledError:
            return

        if not self._stopping and self._get_action_count() == 0:
            try:
                await self.driver.unload_model()
            except BaseException as e:
                logging.exception(f"Component '{self.id}': idle unload failed: {e}")
