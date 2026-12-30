from __future__ import annotations
from typing import Optional, TYPE_CHECKING

from typing import Any, Awaitable, Callable, Dict, List, Optional
from mindor.dsl.schema.component import ModelComponentConfig, ModelTaskType, ModelDriverType
from mindor.dsl.schema.component.impl.model.tasks.common import OnDemandConfig, DeviceDemandSpec
from mindor.dsl.schema.action import ActionConfig, ModelActionConfig
from mindor.dsl.schema.runtime import RuntimeType
from mindor.core.machine.service import MachineService
from ...action.base import ComponentAction
from ...base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ...context import ComponentActionContext
from .base import ModelTaskDriver, ModelTaskDriverRegistry
from .loader import ModelLoader, InProcessModelLoader, IsolatedModelLoader
from .lifecycle import ModelLifecycleManager, ModelLifecycleState
import importlib

if TYPE_CHECKING:
    from .residency import ModelResidencyManager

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
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

        self.driver: ModelTaskDriver = self._create_driver(self.config.task, self.config.driver)

        model_loader = self._create_model_loader()
        on_demand = self.config.on_demand if isinstance(self.config.on_demand, OnDemandConfig) else None
        model_residency_manager = self._get_model_residency_manager()

        self._lifecycle_manager: ModelLifecycleManager = ModelLifecycleManager(
            component=self,
            loader=model_loader,
            on_demand=on_demand,
            model_residency_manager=model_residency_manager,
            action_count=self._get_action_count,
        )

    @property
    def lifecycle_state(self) -> ModelLifecycleState:
        return self._lifecycle_manager.state

    @property
    def last_used_time(self) -> Optional[float]:
        return self._lifecycle_manager.last_used_time

    @property
    def model_in_use_count(self) -> int:
        return self._get_action_count()

    @property
    def demands(self) -> Optional[List[DeviceDemandSpec]]:
        return self.config.demands

    @property
    def on_demand_config(self) -> Optional[OnDemandConfig]:
        return self._lifecycle_manager.on_demand_config

    @property
    def cooldown_period(self) -> float:
        return self._lifecycle_manager.cooldown_period

    @property
    def eviction_grace_period(self) -> float:
        return self._lifecycle_manager.eviction_grace_period

    @property
    def admission_timeout(self) -> float:
        return self._lifecycle_manager.admission_timeout

    async def evict(self) -> bool:
        return await self._lifecycle_manager.evict()

    def _create_driver(self, type: ModelTaskType, driver: ModelDriverType) -> ModelTaskDriver:
        try:
            if type not in ModelTaskDriverRegistry or driver not in ModelTaskDriverRegistry[type]:
                self._load_task_module(type, driver)
            return ModelTaskDriverRegistry[type][driver](self, self.daemon)
        except KeyError:
            raise ValueError(f"Unsupported model task type: {type} on {driver}")

    def _create_model_loader(self) -> ModelLoader:
        if self.config.runtime.type not in (RuntimeType.NATIVE, RuntimeType.EMBEDDED):
            return IsolatedModelLoader(self)

        return InProcessModelLoader(self.driver)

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

    def _get_model_residency_manager(self) -> Optional[ModelResidencyManager]:
        from mindor.core.controller.base import ControllerService

        controller = ControllerService.get_shared_instance()

        if controller is not None:
            return controller.model_residency_manager

        return None

    async def _setup(self) -> None:
        await self.driver.setup()

    async def _teardown(self) -> None:
        await self.driver.teardown()

    async def _start(self) -> None:
        await self.driver.start()
        await self._lifecycle_manager.start()
        await super()._start()

    async def _stop(self) -> None:
        await super()._stop()
        await self._lifecycle_manager.stop()
        await self.driver.stop()

    async def _run(self, action: ActionConfig, context: ComponentActionContext) -> Any:
        await self._lifecycle_manager.prepare()

        return await ModelAction(self, action, self.driver).run(context)

    def _on_action_count_changed(self, count: int) -> None:
        self._lifecycle_manager.on_action_count_changed(count)
