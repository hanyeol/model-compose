from __future__ import annotations

from typing import Any, Optional, Union, Tuple, List, Dict
from mindor.dsl.schema.component import AgentTodoComponentConfig, AgentTodoStorageDriverType
from mindor.dsl.schema.action import (
from mindor.core.machine.service import MachineService
    ActionConfig,
    AgentTodoActionConfig,
    AgentTodoActionMethod,
    AgentTodoItemStatus,
)
from ...action.base import ComponentAction
from ...base import ComponentService, ComponentType, ComponentGlobalConfigs, register_component
from ...context import ComponentActionContext
from .storage.base import AgentTodoStorage, AgentTodoStorageRegistry
import ulid, importlib

_VALID_STATUSES = { status.value for status in AgentTodoItemStatus }

class AgentTodoAction(ComponentAction):
    config: AgentTodoActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: AgentTodoActionConfig,
        max_item_count: Optional[int],
    ):
        super().__init__(owner, config)

        self.max_item_count: Optional[int] = max_item_count

    async def run(self, context: ComponentActionContext, storage: AgentTodoStorage) -> Any:
        session_id = await context.render_variable(self.config.session_id)

        if not session_id:
            raise ValueError(f"'session_id' is required for '{self.config.method.value}' method")

        is_direct_output = not self.config.output or self.config.output == "${result}"

        result = await self._dispatch(context, self.config.method, session_id, storage)
        context.register_source("result", result)

        return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _dispatch(
        self,
        context: ComponentActionContext,
        method: AgentTodoActionMethod,
        session_id: str,
        storage: AgentTodoStorage,
    ) -> Any:
        if method == AgentTodoActionMethod.WRITE:
            raw_items = await context.render_variable(self.config.todos)

            if raw_items is None:
                raise ValueError("'todos' is required for 'write' method")

            if not isinstance(raw_items, list):
                raise TypeError(f"'todos' must be a list after rendering, got {type(raw_items).__name__}")

            if self.max_item_count is not None and len(raw_items) > self.max_item_count:
                raise ValueError(f"todo list exceeds max_item_count={self.max_item_count}: got {len(raw_items)}")

            items = [ self._normalize_item(item, index) for index, item in enumerate(raw_items) ]
            await storage.save(session_id, items)

            return None

        if method == AgentTodoActionMethod.LIST:
            items = await storage.load(session_id)

            if self.config.status is not None:
                target = self.config.status.value
                items = [ item for item in items if item.get("status") == target ]

            return items

        if method == AgentTodoActionMethod.CLEAR:
            await storage.save(session_id, [])
            return None

        if method == AgentTodoActionMethod.DELETE:
            await storage.delete(session_id)
            return None

        raise ValueError(f"Unsupported agent todo action method: {method}")

    def _normalize_item(self, item: Any, index: int) -> Dict[str, Any]:
        if not isinstance(item, dict):
            raise TypeError(f"todos[{index}] must be a dict, got {type(item).__name__}")

        content = item.get("content")
        if not isinstance(content, str) or not content:
            raise ValueError(f"todos[{index}].content must be a non-empty string")

        status = item.get("status", AgentTodoItemStatus.PENDING.value)
        if isinstance(status, AgentTodoItemStatus):
            status = status.value
        if status not in _VALID_STATUSES:
            raise ValueError(f"todos[{index}].status must be one of {sorted(_VALID_STATUSES)}, got {status!r}")

        id = item.get("id") or ulid.ulid()

        return { "id": id, "content": content, "status": status }

@register_component(ComponentType.AGENT_TODO)
class AgentTodoComponent(ComponentService):
    def __init__(
        self,
        id: str,
        config: AgentTodoComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService],
        daemon: bool,
    ):
        super().__init__(id, config, global_configs, machine_service, daemon)

        self._storage: AgentTodoStorage = self._create_storage()

    def _create_storage(self) -> AgentTodoStorage:
        driver = self.config.storage.driver
        try:
            if driver not in AgentTodoStorageRegistry:
                self._load_storage_driver_module(driver)
            return AgentTodoStorageRegistry[driver](self.config.storage)
        except KeyError:
            raise ValueError(f"Unsupported agent todo storage driver: {driver}")

    def _load_storage_driver_module(self, driver: AgentTodoStorageDriverType) -> None:
        """Import the module that registers the given agent todo storage driver.

        Convention: a driver "foo-bar" (AgentTodoStorageDriverType.value) maps to
        mindor.core.component.services.agent_todo.storage.drivers.foo_bar — either
        a single-file module (foo_bar.py) or a package (foo_bar/__init__.py).
        Importing the module triggers its @register_agent_todo_storage decorator,
        populating AgentTodoStorageRegistry.
        """
        driver_module = driver.value.replace("-", "_")

        try:
            importlib.import_module(f"mindor.core.component.services.agent_todo.storage.drivers.{driver_module}")
        except ImportError as e:
            raise ValueError(f"Unsupported agent todo storage driver: {driver}") from e

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return self._storage.get_setup_requirements() or None

    async def _start(self) -> None:
        await self._storage.configure()
        await super()._start()

    async def _stop(self) -> None:
        await super()._stop()
        await self._storage.close()

    async def _run(self, action: ActionConfig, context: ComponentActionContext) -> Any:
        return await AgentTodoAction(
            self,
            action,
            self.config.max_item_count,
        ).run(context, self._storage)
