from __future__ import annotations

from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Awaitable, Callable, Any
from typing_extensions import Self
from abc import ABC, abstractmethod
from pydantic import BaseModel, Field
from mindor.dsl.schema.component import ComponentConfig, ComponentType
from mindor.dsl.schema.action import ActionConfig
from mindor.dsl.schema.listener import ListenerConfig
from mindor.dsl.schema.gateway import GatewayConfig
from mindor.dsl.schema.workflow import WorkflowConfig
from mindor.dsl.schema.machine import MachineConfig, SshMachineConfig, RunPodMachineConfig, VastaiMachineConfig
from mindor.dsl.schema.runtime import RemoteTransportConfig
from mindor.dsl.schema.runtime import RuntimeType
from mindor.core.foundation.async_service import AsyncService
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamEncodingIterator
from mindor.core.utils.work_queue import WorkQueue
from mindor.core.utils.active_counter import ActiveCounter
from mindor.core.utils.time import TimeTracker
from mindor.core.logger import logging
from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from .context import ComponentActionContext
from .streaming import ComponentOutputStreamIterator, ComponentOutputStreamEncodingIterator, StreamTerminatedEvent
import asyncio, functools

class ActionResolver:
    def __init__(self, actions: List[ActionConfig]):
        self.actions: List[ActionConfig] = actions

    def resolve(self, action_id: str, raise_on_error: bool = True) -> Union[Tuple[str, ActionConfig], Tuple[None, None]]:
        if action_id == "__default__":
            action = self.actions[0] if len(self.actions) == 1 else None
            action = action or next((action for action in self.actions if action.default), None)
        else:
            action = next((action for action in self.actions if action.id == action_id), None)

        if action is None:
            if raise_on_error:
                raise LookupError(f"Action not found: {action_id}")
            else:
                return (None, None)

        return action.id, action

class ComponentGlobalConfigs(BaseModel):
    machines:   List[MachineConfig]   = Field(default_factory=list)
    components: List[ComponentConfig] = Field(default_factory=list)
    listeners:  List[ListenerConfig]  = Field(default_factory=list)
    gateways:   List[GatewayConfig]   = Field(default_factory=list)
    workflows:  List[WorkflowConfig]  = Field(default_factory=list)

    @classmethod
    def create(cls,
        machines:   List[MachineConfig],
        components: List[ComponentConfig],
        listeners:  List[ListenerConfig],
        gateways:   List[GatewayConfig],
        workflows:  List[WorkflowConfig],
    ) -> Self:
        return cls(
            machines=machines,
            components=components,
            listeners=listeners,
            gateways=gateways,
            workflows=workflows,
        )

class ComponentDriver(AsyncService):
    """Base for a component's backend implementation selected by ``config.driver``.

    Every driver lives inside a wrapping ``ComponentService`` and is created
    from the DSL's ``<Name>DriverType`` enum. Splitting driver from service
    lets ``ComponentService`` consolidate lifecycle and requirement forwarding
    for the common single-driver case. The driver reads ``id`` and ``config``
    off its owner so both sides share one source of truth and the driver can
    call back into the service (e.g. to resolve other components).
    """

    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(daemon)

        self.owner: ComponentService = owner

    @property
    def id(self) -> str:
        return self.owner.id

    @property
    def config(self) -> ComponentConfig:
        return self.owner.config

    async def _run_in_executor(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        return await self.owner.run_in_executor(fn, *args, **kwargs)

class ComponentService(AsyncService):
    def __init__(
        self,
        id: str,
        config: ComponentConfig,
        global_configs: ComponentGlobalConfigs,
        daemon: bool
    ):
        super().__init__(daemon)

        self.id: str = id
        self.config: ComponentConfig = config
        self.global_configs: ComponentGlobalConfigs = global_configs
        self.work_queue: Optional[WorkQueue] = None
        self.driver: Optional[ComponentDriver] = None

        self._runtime_manager = None
        self._active_counter: ActiveCounter = ActiveCounter(on_change=self._on_count_changed)
        self._executor: Optional[ThreadPoolExecutor] = None

        if self.config.max_concurrent_count > 0:
            self.work_queue = WorkQueue(
                self.config.max_concurrent_count,
                self._run,
                on_count_changed=self._on_count_changed,
            )

    def get_declared_requirements(self) -> List[str]:
        requirements = super().get_declared_requirements()

        if self.driver is not None:
            requirements.extend(self.driver.get_declared_requirements())

        return requirements

    async def setup(self) -> None:
        self._runtime_manager = self._create_runtime_manager()

        if self._runtime_manager is not None:
            # Isolated runtime: provision its environment (image + container
            # create, or venv + requirements) up front, so start() is fast.
            # Host-side dependency install is skipped — those packages belong
            # inside the isolated environment, not the parent interpreter.
            await self._runtime_manager.setup()

            return

        # Native/embedded runtime: install dependencies on the host.
        await super().setup()

    async def teardown(self) -> None:
        if self._runtime_manager is not None:
            try:
                await self._runtime_manager.teardown()
            finally:
                self._runtime_manager = None

            return

        await super().teardown()

    async def start(self, background: bool = False) -> None:
        if self._runtime_manager is not None:
            await self._runtime_manager.start()
            self._started = True

            logging.info(f"Component '{self.id}' started with {self.config.runtime.type.value} runtime")

            return

        if self.config.max_concurrent_count > 0:
            # Pin blocking driver calls to a bounded pool so glibc thread arenas
            # don't accumulate per-call CPU allocations across the default pool's
            # ~min(32, cpu+4) threads.
            self._executor = ThreadPoolExecutor(
                max_workers=self.config.max_concurrent_count,
                thread_name_prefix=f"component-{self.id}",
            )

        await super().start(background)
        await self.wait_until_ready()

    async def stop(self) -> None:
        if self._runtime_manager is not None:
            await self._runtime_manager.stop()
            self._started = False

            logging.info(f"Component '{self.id}' {self.config.runtime.type.value} runtime stopped")

            return

        try:
            await super().stop()
        finally:
            if self._executor is not None:
                self._executor.shutdown(wait=True, cancel_futures=False)
                self._executor = None

    async def run(
        self,
        action_id: str,
        run_id: str,
        input: Dict[str, Any],
        workflow=None,
        job_id: Optional[str] = None,
        on_event: Optional[Callable[[Dict[str, Any]], Awaitable[None]]] = None,
    ) -> Dict[str, Any]:
        if self._runtime_manager is not None:
            # Bridge parent-side workflow event notifier into the worker via IPC.
            # In-worker `ComponentService.run` receives these events through its own
            # `on_event` param and re-emits them locally via the context notifier.
            return await self._runtime_manager.run(
                action_id,
                run_id,
                input,
                on_event=self._build_runtime_event_forwarder(workflow, job_id, run_id)
            )

        _, action = ActionResolver(self.config.actions).resolve(action_id)
        context = ComponentActionContext(
            run_id,
            input,
            workflow=workflow,
            component_id=self.id,
            component_type=self.config.type.value,
            job_id=job_id,
            on_event=on_event,
        )

        time_tracker = TimeTracker()
        await context.event_notifier.notify("started", input=input)

        try:
            if self.work_queue:
                output = await (await self.work_queue.schedule(action, context))

                # WorkQueue's own counter releases when the handler returns, i.e.
                # before iteration starts. Hold the component counter until the
                # consumer drains the stream so shutdown waits for it.
                if isinstance(output, (StreamIterator, AsyncIterator)):
                    self._active_counter.acquire()
            else:
                self._active_counter.acquire()

                try:
                    output = await self._run(action, context)

                    if not isinstance(output, (StreamIterator, AsyncIterator)):
                        self._active_counter.release()
                except:
                    self._active_counter.release()

                    raise
        except asyncio.CancelledError:
            await context.clear_sources()
            await context.event_notifier.notify("cancelled", elapsed=time_tracker.elapsed())

            raise
        except Exception as e:
            await context.clear_sources()
            await context.event_notifier.notify("failed", elapsed=time_tracker.elapsed(), error=str(e))

            raise

        if isinstance(output, (StreamIterator, AsyncIterator)):
            async def _on_terminated(event: StreamTerminatedEvent, error: Optional[str]) -> None:
                try:
                    if event == "completed":
                        await context.event_notifier.notify("completed", elapsed=time_tracker.elapsed(), output=None)
                    elif event == "cancelled":
                        await context.event_notifier.notify("cancelled", elapsed=time_tracker.elapsed())
                    else:
                        await context.event_notifier.notify("failed", elapsed=time_tracker.elapsed(), error=error)
                finally:
                    await context.clear_sources()
                    self._active_counter.release()

            if isinstance(output, StreamEncodingIterator):
                return ComponentOutputStreamEncodingIterator(output, _on_terminated)

            return ComponentOutputStreamIterator(output, _on_terminated)

        await context.event_notifier.notify("completed", elapsed=time_tracker.elapsed(), output=output)
        await context.clear_sources()

        return output

    async def run_in_executor(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        return await self._run_in_executor(fn, *args, **kwargs)

    def create_component(self, component_id: str) -> ComponentService:
        return self._create_component(component_id)

    async def _start(self) -> None:
        if self.work_queue:
            await self.work_queue.start()

        await super()._start()

    async def _stop(self) -> None:
        if self.work_queue:
            await self.work_queue.stop()

        await self._active_counter.wait_for_zero()

        await super()._stop()

    async def _run_in_executor(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        return await asyncio.get_running_loop().run_in_executor(
            self._executor,
            functools.partial(fn, *args, **kwargs)
        )

    async def _install_package(self, package_spec: str, repository: Optional[str]) -> None:
        logging.info(f"Installing required module: {package_spec}")

        await super()._install_package(package_spec, repository)

    def _create_component(self, component_id: str) -> ComponentService:
        from .component import ComponentResolver, create_component

        resolver = ComponentResolver(self.global_configs.components)
        id, config = resolver.resolve(component_id)

        return create_component(id, config, self.global_configs, daemon=False)

    def _create_runtime_manager(self):
        component_config = self._resolve_runtime_remote_machine()
        remote = getattr(component_config.runtime, "remote", None)
        machine_config = remote.machine if remote is not None else None

        if isinstance(machine_config, RunPodMachineConfig):
            from .runtime.runpod import ComponentRunPodMachineManager
            return ComponentRunPodMachineManager(self.id, component_config, self.global_configs, machine_config)

        if isinstance(machine_config, VastaiMachineConfig):
            from .runtime.vastai import ComponentVastaiMachineManager
            return ComponentVastaiMachineManager(self.id, component_config, self.global_configs, machine_config)

        runtime_type = component_config.runtime.type

        if runtime_type == RuntimeType.PROCESS:
            from .runtime.process import ComponentProcessRuntimeManager
            return ComponentProcessRuntimeManager(self.id, component_config, self.global_configs)

        if runtime_type == RuntimeType.VIRTUALENV:
            from .runtime.virtualenv import ComponentVirtualEnvRuntimeManager
            return ComponentVirtualEnvRuntimeManager(self.id, component_config, self.global_configs)

        if runtime_type == RuntimeType.DOCKER:
            from .runtime.docker import ComponentDockerRuntimeManager
            return ComponentDockerRuntimeManager(self.id, component_config, self.global_configs)

        if runtime_type == RuntimeType.APPLE_CONTAINER:
            from .runtime.apple_container import ComponentAppleContainerRuntimeManager
            return ComponentAppleContainerRuntimeManager(self.id, component_config, self.global_configs)

        return None

    def _resolve_runtime_remote_machine(self) -> ComponentConfig:
        """Inline a named-machine reference so downstream managers always see
        `runtime.remote.machine` as a resolved MachineConfig, never a bare id."""
        remote = getattr(self.config.runtime, "remote", None)

        if remote is None or not isinstance(remote.machine, str):
            return self.config

        resolved = None

        for machine in self.global_configs.machines:
            if machine.id == remote.machine:
                resolved = machine
                break

        if resolved is None:
            raise LookupError(f"runtime.remote.machine references unknown machine '{remote.machine}'")

        projected_remote = remote.model_copy(update={"machine": resolved})
        projected_runtime = self.config.runtime.model_copy(update={"remote": projected_remote})

        return self.config.model_copy(update={"runtime": projected_runtime})

    def _build_runtime_event_forwarder(
        self,
        workflow,
        job_id: Optional[str],
        run_id: str,
    ) -> Optional[Callable[[Dict[str, Any]], Awaitable[None]]]:
        notifier = workflow.component_event_notifier if workflow is not None else None

        if notifier is None:
            return None

        async def _forward(payload: Dict[str, Any]) -> None:
            await notifier.notify(
                event=payload["event"],
                job_id=job_id,
                component_id=self.id,
                component_type=self.config.type.value,
                run_id=run_id,
                kind=payload.get("kind"),
                elapsed=payload.get("elapsed"),
                input=payload.get("input"),
                output=payload.get("output"),
                error=payload.get("error"),
            )

        return _forward

    def _get_action_count(self) -> int:
        count = self._active_counter.count

        if self.work_queue is not None:
            count += self.work_queue._active_counter.count

        return count

    def _on_count_changed(self, _: int) -> None:
        self._on_action_count_changed(self._get_action_count())

    def _on_action_count_changed(self, count: int) -> None:
        pass

    @abstractmethod
    async def _run(self, action: ActionConfig, context: ComponentActionContext) -> Any:
        pass

def register_component(type: ComponentType):
    def decorator(cls: Type[ComponentService]) -> Type[ComponentService]:
        ComponentRegistry[type] = cls
        return cls
    return decorator

ComponentRegistry: Dict[ComponentType, Type[ComponentService]] = {}
