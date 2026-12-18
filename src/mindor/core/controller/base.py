from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Annotated, Any, Callable, Awaitable
from collections.abc import AsyncIterator
from enum import Enum
from dataclasses import dataclass
from mindor.dsl.schema.controller import ControllerConfig
from mindor.dsl.schema.machine import MachineConfig
from mindor.dsl.schema.component import ComponentConfig
from mindor.dsl.schema.listener import ListenerConfig
from mindor.dsl.schema.gateway import GatewayConfig
from mindor.dsl.schema.system import SystemConfig
from mindor.dsl.schema.workflow import WorkflowConfig
from mindor.dsl.schema.runtime import RuntimeType
from mindor.dsl.schema.tracer import TracerConfig
from mindor.dsl.schema.logger import LoggerConfig, LoggerType, ConsoleLoggerConfig
from mindor.core.controller.adapters import create_controller_adapter
from mindor.core.controller.webui import ControllerWebUI, create_webui
from mindor.core.component import ComponentService, ComponentGlobalConfigs, create_component
from mindor.core.component.services.model.residency import ModelResidencyManager
from mindor.core.listener import ListenerService, create_listener
from mindor.core.gateway import GatewayService, create_gateway
from mindor.core.machine.service import MachineService
from mindor.core.system import SystemService, create_system
from mindor.core.workflow import Workflow, WorkflowResolver, create_workflow
from mindor.core.workflow.interrupt import InterruptHandler, InterruptPoint
from mindor.core.workflow.schema import WorkflowSchema, create_workflow_schemas
from mindor.core.workflow.job.streaming import JobOutputStreamEncodingIterator
from mindor.core.tracer import TracerService, create_tracer
from mindor.core.logger import LoggerService, create_logger, logging
from mindor.core.foundation.async_service import AsyncService
from mindor.core.foundation.variable.time import parse_time
from mindor.core.foundation.streaming.resources import StreamResource
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.variable.atomic import AtomicDict, AtomicList
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.work_queue import WorkQueue
from mindor.core.utils.event_dispatcher import EventDispatcher
from mindor.core.utils.caching import ExpiringDict
from mindor.core.utils.time import TimeTracker
from mindor.core.controller.errors import (
    TaskNotFoundError,
    TaskNotInterruptedError,
    TaskAlreadyFinishedError,
    TaskCancelInProgressError,
    InterruptNotActiveError,
)
from mindor.core.errors import ShutdownError
from .streaming import TaskOutputStreamIterator, TaskOutputStreamEncodingIterator, TaskOutputStreamResource
from .runtime.base.specs import ControllerRuntimeSpecs
from .runtime.native import ControllerNativeRuntimeManager
from .runtime.docker import ControllerDockerRuntimeManager
from .runtime.apple_container import ControllerAppleContainerRuntimeManager
from threading import Lock
from pathlib import Path
import asyncio, os, signal, ulid, threading

if TYPE_CHECKING:
    from mindor.core.controller.adapters.base import ControllerAdapterService
    from mindor.core.controller.queue import ControllerQueueService

class TaskStatus(str, Enum):
    PENDING     = "pending"
    PROCESSING  = "processing"
    INTERRUPTED = "interrupted"
    CANCELLING  = "cancelling"
    CANCELLED   = "cancelled"
    STREAMING   = "streaming"
    COMPLETED   = "completed"
    FAILED      = "failed"

class TaskPriority(str, Enum):
    LOWEST  = "lowest"
    LOW     = "low"
    NORMAL  = "normal"
    HIGH    = "high"
    HIGHEST = "highest"

TaskEventType = Literal[ "started", "interrupted", "resumed", "cancelled", "streaming", "completed", "failed" ]

# Relative weights fed to the WorkQueue heap; only ordering matters.
_TASK_PRIORITY_VALUES: Dict[TaskPriority, int] = {
    TaskPriority.LOWEST:  -2,
    TaskPriority.LOW:     -1,
    TaskPriority.NORMAL:   0,
    TaskPriority.HIGH:     1,
    TaskPriority.HIGHEST:  2,
}

@dataclass
class InterruptState:
    id: str
    job_id: str
    phase: Literal[ "before", "after" ]
    run_id: Optional[str] = None
    message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class TaskState:
    task_id: str
    status: TaskStatus
    workflow_id: Optional[str] = None
    input: Optional[Any] = None
    output: Optional[Any] = None
    error: Optional[str] = None
    interrupt: Optional[List[InterruptState]] = None
    elapsed: Optional[float] = None
    session_id: Optional[str] = None
    metadata: Optional[Any] = None
    priority: TaskPriority = TaskPriority.NORMAL

@dataclass
class TaskEvent:
    task_id: str
    event: TaskEventType
    status: TaskStatus
    workflow_id: Optional[str] = None
    input: Optional[Any] = None
    output: Optional[Any] = None
    error: Optional[str] = None
    interrupt: Optional[List[InterruptState]] = None
    elapsed: Optional[float] = None
    session_id: Optional[str] = None
    metadata: Optional[Any] = None

@dataclass
class JobEvent:
    task_id: str
    workflow_id: str
    job_id: str
    job_type: str
    event: Literal[ "started", "cancelled", "completed", "failed", "routed" ]
    run_id: Optional[Union[str, List[str]]] = None
    elapsed: Optional[float] = None
    input: Optional[Any] = None
    output: Optional[Any] = None
    error: Optional[str] = None
    next_job_id: Optional[str] = None

@dataclass
class ComponentEvent:
    task_id: str
    workflow_id: str
    job_id: str
    component_id: str
    component_type: str
    run_id: str
    event: Literal[ "started", "cancelled", "completed", "failed", "internal" ]
    kind: Optional[str] = None
    elapsed: Optional[float] = None
    input: Optional[Any] = None
    output: Optional[Any] = None
    error: Optional[str] = None

TaskStateListener = Callable[[str, TaskState], Awaitable[None]]
TaskEventListener = Callable[[TaskEvent], Awaitable[None]]
JobEventListener = Callable[[JobEvent], Awaitable[None]]
ComponentEventListener = Callable[[ComponentEvent], Awaitable[None]]
TaskEventCallback = Callable[[Union[TaskState, TaskEvent, JobEvent, ComponentEvent]], Awaitable[None]]

class ControllerService(AsyncService):
    _shared_instance: Optional[ControllerService] = None
    _shared_instance_lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._shared_instance_lock:
            if cls._shared_instance is None:
                cls._shared_instance = super().__new__(cls)

        return cls._shared_instance

    @classmethod
    def get_shared_instance(cls) -> Optional[ControllerService]:
        return cls._shared_instance

    def __init__(
        self,
        config: ControllerConfig,
        workflows: List[WorkflowConfig],
        machines: List[MachineConfig],
        components: List[ComponentConfig],
        systems: List[SystemConfig],
        listeners: List[ListenerConfig],
        gateways: List[GatewayConfig],
        tracers: List[TracerConfig],
        loggers: List[LoggerConfig],
        daemon: bool
    ):
        super().__init__(daemon)

        self.config: ControllerConfig = config
        self.workflows: List[WorkflowConfig] = workflows
        self.machines: List[MachineConfig] = machines
        self.components: List[ComponentConfig] = components
        self.listeners: List[ListenerConfig] = listeners
        self.gateways: List[GatewayConfig] = gateways
        self.systems: List[SystemConfig] = systems
        self.tracers: List[TracerConfig] = tracers
        self.loggers: List[LoggerConfig] = loggers
        self.workflow_schemas: Dict[str, WorkflowSchema] = create_workflow_schemas(self.workflows, self.components, exclude_private=True)
        self.task_queue: Optional[WorkQueue] = None
        self.task_states: ExpiringDict[TaskState] = ExpiringDict()
        self.task_states_lock: Lock = Lock()
        self.interrupt_handlers: Dict[str, InterruptHandler] = {}
        self.cancellation_tokens: Dict[str, CancellationToken] = {}
        self.task_events: Dict[str, asyncio.Event] = {}

        self._machine_service: MachineService = MachineService()
        self._model_residency_manager: ModelResidencyManager = ModelResidencyManager()
        self._queue: Optional[ControllerQueueService] = None
        self._inflight_tasks: Dict[str, asyncio.Task] = {}
        self._shutdown_pending: bool = False
        self._shutting_down: bool = False
        self._shutdown_signal: Optional[int] = None
        self._task_state_listeners: List[TaskStateListener] = []
        self._task_event_listeners: List[TaskEventListener] = []
        self._job_event_listeners: List[JobEventListener] = []
        self._component_event_listeners: List[ComponentEventListener] = []
        self._task_event_callbacks: Dict[str, TaskEventCallback] = {}
        self._task_previous_status: Dict[str, TaskStatus] = {}
        self._event_dispatcher: EventDispatcher = EventDispatcher()
        self._output_renderer: TaskOutputRenderer = TaskOutputRenderer()

        if self.config.max_concurrent_count > 0:
            self.task_queue = WorkQueue(self.config.max_concurrent_count, self._run_workflow)

        if self.config.queue:
            from mindor.core.controller.queue import ControllerQueueService
            self._queue = ControllerQueueService(self.config.queue)

    async def launch_services(self, detach: bool, verbose: bool) -> None:
        if self.config.runtime.type == RuntimeType.NATIVE:
            if detach:
                await self._setup_loggers(verbose)
                await self._start_loggers(verbose)
                await ControllerNativeRuntimeManager().launch_detached()
                await self._stop_loggers()

                return

            await self._setup_loggers(verbose)
            await self._start_loggers(verbose)
            await self._setup_systems()
            await self._setup_listeners()
            await self._setup_gateways()
            await self._setup_components()
            await self._setup_adapters()
            await self._setup_tracers()

            if self.config.webui:
                await self._setup_webui()

            await self.start()

            try:
                await self.wait_until_stopped()
            except (asyncio.CancelledError, KeyboardInterrupt):
                pass
            finally:
                await self._stop()

                if self.config.webui:
                    await self._teardown_webui()

                await self._teardown_tracers()
                await self._teardown_adapters()
                await self._teardown_components()
                await self._teardown_gateways()
                await self._teardown_listeners()
                await self._teardown_systems()
                await self._machine_service.terminate()

                await self._stop_loggers()
                await self._teardown_loggers()

            if self._shutdown_signal is not None:
                # Restore the default disposition and re-send to self so the
                # process exits with the signal's canonical status (128+sig)
                # rather than Python's normal exit 0.
                signal.signal(self._shutdown_signal, signal.SIG_DFL)
                os.kill(os.getpid(), self._shutdown_signal)

            return

        if self.config.runtime.type == RuntimeType.DOCKER:
            await self._setup_loggers()
            await self._start_loggers()
            await ControllerDockerRuntimeManager(self.config, verbose).launch(self._get_runtime_specs(), detach)
            await self._stop_loggers()

            return

        if self.config.runtime.type == RuntimeType.APPLE_CONTAINER:
            await self._setup_loggers()
            await self._start_loggers()
            await ControllerAppleContainerRuntimeManager(self.config, verbose).launch(self._get_runtime_specs(), detach)
            await self._stop_loggers()

            return

    async def terminate_services(self, verbose: bool) -> None:
        if self.config.runtime.type == RuntimeType.NATIVE:
            await self._start_loggers(verbose)
            await ControllerNativeRuntimeManager().stop()
            await self._stop_loggers()
            await self._teardown_loggers()

            return

        if self.config.runtime.type == RuntimeType.DOCKER:
            await self._start_loggers()
            await ControllerDockerRuntimeManager(self.config, verbose).terminate()
            await self._stop_loggers()
            await self._teardown_loggers()

            return

        if self.config.runtime.type == RuntimeType.APPLE_CONTAINER:
            await self._start_loggers()
            await ControllerAppleContainerRuntimeManager(self.config, verbose).terminate()
            await self._stop_loggers()
            await self._teardown_loggers()

            return

    async def setup_services(self, verbose: bool) -> None:
        if self.config.runtime.type != RuntimeType.NATIVE:
            return

        await self._setup_loggers(verbose)
        await self._start_loggers(verbose)

        try:
            await self._setup_systems()
            await self._setup_listeners()
            await self._setup_gateways()
            await self._setup_components()
            await self._setup_adapters()
            await self._setup_tracers()

            if self.config.webui:
                await self._setup_webui()
        finally:
            await self._stop_loggers()

    async def start_services(self, verbose: bool) -> None:
        if self.config.runtime.type == RuntimeType.NATIVE:
            await self._start_loggers(verbose)
            await self.start()

            try:
                await self.wait_until_stopped()
            except (asyncio.CancelledError, KeyboardInterrupt):
                pass
            finally:
                await self._stop()
                await self._stop_loggers()

            if self._shutdown_signal is not None:
                # Restore the default disposition and re-send to self so the
                # process exits with the signal's canonical status (128+sig)
                # rather than Python's normal exit 0.
                signal.signal(self._shutdown_signal, signal.SIG_DFL)
                os.kill(os.getpid(), self._shutdown_signal)

            return

        if self.config.runtime.type == RuntimeType.DOCKER:
            await self._start_loggers()
            await ControllerDockerRuntimeManager(self.config, verbose).start()
            await self._stop_loggers()

            return

        if self.config.runtime.type == RuntimeType.APPLE_CONTAINER:
            await self._start_loggers()
            await ControllerAppleContainerRuntimeManager(self.config, verbose).start()
            await self._stop_loggers()

            return

    async def stop_services(self, verbose: bool) -> None:
        if self.config.runtime.type == RuntimeType.NATIVE:
            await self._start_loggers(verbose)
            await ControllerNativeRuntimeManager().stop()
            await self._stop_loggers()

            return

        if self.config.runtime.type == RuntimeType.DOCKER:
            await self._start_loggers()
            await ControllerDockerRuntimeManager(self.config, verbose).stop()
            await self._stop_loggers()

            return

        if self.config.runtime.type == RuntimeType.APPLE_CONTAINER:
            await self._start_loggers()
            await ControllerAppleContainerRuntimeManager(self.config, verbose).stop()
            await self._stop_loggers()

            return

    def request_to_shutdown(self, sig: int) -> None:
        # Records the signal that initiated shutdown so the launch path can
        # propagate it to the final exit status after cleanup completes.
        # Only the first signal is retained; subsequent ones are ignored.
        if self._shutdown_signal is None:
            self._shutdown_signal = sig

    @property
    def is_shutdown_pending(self) -> bool:
        return self._shutdown_pending

    @property
    def is_shutting_down(self) -> bool:
        return self._shutting_down

    @property
    def model_residency_manager(self) -> ModelResidencyManager:
        return self._model_residency_manager

    async def run_workflow(
        self,
        workflow_id: str,
        input: Dict[str, Any],
        task_id: Optional[str] = None,
        wait_for_completion: bool = True,
        stop_at_streaming: bool = False,
        on_interrupt: Optional[Callable[[List[InterruptState]], Awaitable[Any]]] = None,
        on_event: Optional[TaskEventCallback] = None,
        session_id: Optional[str] = None,
        metadata: Optional[Any] = None,
        priority: TaskPriority = TaskPriority.NORMAL
    ) -> TaskState:
        if self._shutting_down:
            raise ShutdownError("Service is shutting down")

        task_id = task_id or ulid.ulid()
        state = TaskState(
            task_id=task_id,
            status=TaskStatus.PENDING,
            workflow_id=workflow_id,
            session_id=session_id,
            metadata=metadata,
            priority=priority
        )

        with self.task_states_lock:
            self.task_states.set(task_id, state)

        if on_event is not None:
            self._task_event_callbacks[task_id] = on_event

        try:
            if self.task_queue and any(workflow.id == workflow_id for workflow in self.workflows):
                future = await self.task_queue.schedule(
                    task_id,
                    workflow_id,
                    input,
                    on_interrupt,
                    session_id,
                    metadata,
                    priority=_TASK_PRIORITY_VALUES[priority]
                )
                task = asyncio.ensure_future(future)
            else:
                task = asyncio.create_task(self._run_workflow(
                    task_id,
                    workflow_id,
                    input,
                    on_interrupt,
                    session_id,
                    metadata
                ))
        except Exception as e:
            self._task_event_callbacks.pop(task_id, None)
            state = TaskState(
                task_id=task_id,
                status=TaskStatus.FAILED,
                workflow_id=workflow_id,
                error=str(e),
                session_id=session_id,
                metadata=metadata,
                priority=priority
            )

            with self.task_states_lock:
                self.task_states.set(task_id, state, 1 * 3600)

            self._signal_task_state_change(task_id)
            self._notify_task_state_change(task_id)

            raise

        self._inflight_tasks[task_id] = task
        task.add_done_callback(lambda t: self._inflight_tasks.pop(task_id, None))
        task.add_done_callback(lambda t: self._handle_task_failure(task_id, workflow_id, t))

        if on_event is not None:
            def _cleanup_callback(_, tid=task_id):
                self._task_event_callbacks.pop(tid, None)
                self._event_dispatcher.unregister(("callback", tid))

            task.add_done_callback(_cleanup_callback)

        if wait_for_completion:
            state = await self._wait_for_terminal_state(task_id, include_streaming=stop_at_streaming)

        return state

    async def resume_workflow(
        self,
        task_id: str,
        answer: Optional[Dict[str, Any]] = None,
        wait_for_completion: bool = False,
        stop_at_streaming: bool = False,
    ) -> TaskState:
        with self.task_states_lock:
            state = self.task_states.get(task_id)

        if not state:
            raise TaskNotFoundError(f"Task not found: {task_id}")

        if state.status != TaskStatus.INTERRUPTED:
            raise TaskNotInterruptedError(f"Task '{task_id}' is not in interrupted state (current: {state.status})")

        handler = self.interrupt_handlers.get(task_id)

        if not handler:
            raise InterruptNotActiveError(f"No active interrupt handler for task '{task_id}'")

        # Partial resume: resolve the ids provided; keep the rest pending.
        # Unknown ids are silently ignored. `answer=None` resolves every
        # pending point for this task with a None answer (auto-approve path).
        handler.resolve(task_id, answer)
        points = handler.points_for_task(task_id)

        if points:
            interrupts = [
                InterruptState(
                    id=point.id,
                    job_id=point.job_id,
                    run_id=point.run_id,
                    phase=point.phase,
                    message=point.message,
                    metadata=point.metadata,
                )
                for point in points
            ]
            state = TaskState(
                task_id=task_id,
                status=TaskStatus.INTERRUPTED,
                workflow_id=state.workflow_id,
                input=state.input,
                interrupt=interrupts,
                session_id=state.session_id,
                metadata=state.metadata,
            )
        else:
            state = TaskState(
                task_id=task_id,
                status=TaskStatus.PROCESSING,
                workflow_id=state.workflow_id,
                input=state.input,
                session_id=state.session_id,
                metadata=state.metadata,
            )

        with self.task_states_lock:
            self.task_states.set(task_id, state)

        self._signal_task_state_change(task_id)
        self._notify_task_state_change(task_id)

        if wait_for_completion:
            state = await self._wait_for_terminal_state(task_id, include_streaming=stop_at_streaming)

        return state

    async def cancel_workflow(self, task_id: str, wait_for_completion: bool = True) -> TaskState:
        with self.task_states_lock:
            state = self.task_states.get(task_id)

            if not state:
                raise TaskNotFoundError(f"Task not found: {task_id}")

            if state.status in (TaskStatus.CANCELLED, TaskStatus.COMPLETED, TaskStatus.FAILED):
                raise TaskAlreadyFinishedError(f"Task '{task_id}' has already finished: {state.status}")

            if state.status == TaskStatus.CANCELLING:
                raise TaskCancelInProgressError(f"Task '{task_id}' is already being cancelled")

            task = self._inflight_tasks.get(task_id)
            state = TaskState(
                task_id=task_id,
                status=TaskStatus.CANCELLING,
                workflow_id=state.workflow_id,
                input=state.input,
                session_id=state.session_id,
                metadata=state.metadata
            )

            self.task_states.set(task_id, state)

        self._signal_task_state_change(task_id)
        self._notify_task_state_change(task_id)

        token = self.cancellation_tokens.get(task_id)

        if token:
            token.cancel()

        handler = self.interrupt_handlers.get(task_id)

        if handler:
            handler.cancel(task_id)

        if self._queue and not any(workflow.id == state.workflow_id for workflow in self.workflows):
            try:
                await self._queue.cancel(task_id)
            except Exception as e:
                logging.warning("Failed to publish cancel for task %s: %s", task_id, e)

        if task is not None:
            task.cancel()

        if wait_for_completion:
            state = await self._wait_for_terminal_state(task_id)

        return state

    async def wait_for_terminal_state(self, task_id: str, stop_at_streaming: bool = False) -> TaskState:
        return await self._wait_for_terminal_state(task_id, include_streaming=stop_at_streaming)

    def add_task_state_listener(self, listener: TaskStateListener) -> None:
        if listener not in self._task_state_listeners:
            self._task_state_listeners.append(listener)

    def remove_task_state_listener(self, listener: TaskStateListener) -> None:
        try:
            self._task_state_listeners.remove(listener)
        except ValueError:
            pass

    def add_task_event_listener(self, listener: TaskEventListener) -> None:
        if listener not in self._task_event_listeners:
            self._task_event_listeners.append(listener)

    def remove_task_event_listener(self, listener: TaskEventListener) -> None:
        try:
            self._task_event_listeners.remove(listener)
        except ValueError:
            pass

    def add_job_event_listener(self, listener: JobEventListener) -> None:
        if listener not in self._job_event_listeners:
            self._job_event_listeners.append(listener)

    def remove_job_event_listener(self, listener: JobEventListener) -> None:
        try:
            self._job_event_listeners.remove(listener)
        except ValueError:
            pass

    def add_component_event_listener(self, listener: ComponentEventListener) -> None:
        if listener not in self._component_event_listeners:
            self._component_event_listeners.append(listener)

    def remove_component_event_listener(self, listener: ComponentEventListener) -> None:
        try:
            self._component_event_listeners.remove(listener)
        except ValueError:
            pass

    def get_task_state(self, task_id: str) -> Optional[TaskState]:
        with self.task_states_lock:
            return self.task_states.get(task_id)

    def is_workflow_available(self, workflow_id: str) -> bool:
        if workflow_id in self.workflow_schemas or self._queue:
            return True
        return False

    async def _start(self) -> None:
        if self.task_queue:
            await self.task_queue.start()

        if self._queue:
            await self._queue.start()

        await self._start_tracers()

        if self.daemon:
            await self._start_systems()
            await self._start_listeners()
            await self._start_gateways()
            await self._start_components()
            await self._start_adapters()

            if self.config.webui:
                await self._start_webui()

            asyncio.create_task(self._watch_stop_request())

        await super()._start()

    async def _stop(self) -> None:
        pending_period = parse_time(self.config.shutdown_pending_period)
        timeout        = parse_time(self.config.shutdown_timeout)

        if pending_period > 0:
            self._shutdown_pending = True

            logging.info("Shutdown pending: waiting %s for traffic to drain...", self.config.shutdown_pending_period)

            await asyncio.sleep(pending_period)

        self._shutting_down = True

        if self._inflight_tasks:
            logging.info("Waiting for %d in-flight task(s) to complete...", len(self._inflight_tasks))

            _, pending = await asyncio.wait(self._inflight_tasks.values(), timeout=timeout)

            if pending:
                logging.warning("Cancelling %d task(s) that did not complete within timeout", len(pending))

                for task in pending:
                    task.cancel()

                await asyncio.gather(*pending, return_exceptions=True)

        # Drain pending event notifications while listeners/adapters/components
        # are still alive. Runs on both daemon and non-daemon (e.g. `run`) paths.
        await self._event_dispatcher.close()

        if self.task_queue:
            await self.task_queue.stop(timeout=timeout)

        if self._queue:
            await self._queue.stop()

        if self.daemon:
            await self._stop_adapters()
            await self._stop_components()
            await self._stop_gateways()
            await self._stop_listeners()
            await self._stop_systems()

            if self.config.webui:
                await self._stop_webui()

            await self._model_residency_manager.dispose()

        await self._stop_tracers()

        await super()._stop()

    async def _serve(self) -> None:
        adapter_tasks = [ adapter.daemon_task for adapter in self._create_adapters() if adapter.daemon_task ]

        if adapter_tasks:
            await asyncio.gather(*adapter_tasks)

    async def _shutdown(self) -> None:
        for adapter in self._create_adapters():
            await adapter._shutdown()

    async def _watch_stop_request(self, interval: float = 1.0) -> None:
        stop_file = Path.cwd() / ".stop"
        stop_file.unlink(missing_ok=True) # Clear any stale file from a previous run

        while self.started:
            if stop_file.exists():
                stop_file.unlink(missing_ok=True)
                # Route through SIGTERM so the shutdown path is identical to
                # external kill -TERM: uvicorn's signal handler fires, cleanup
                # runs in the launch path's finally, and the exit status
                # reflects the signal.
                os.kill(os.getpid(), signal.SIGTERM)

                break

            await asyncio.sleep(interval)

    # systems
    async def _setup_systems(self) -> None:
        await asyncio.gather(*[ system.setup() for system in self._create_systems() ])

    async def _teardown_systems(self) -> None:
        await asyncio.gather(*[ system.teardown() for system in self._create_systems() ])

    async def _start_systems(self) -> None:
        await asyncio.gather(*[ system.start() for system in self._create_systems() ])

    async def _stop_systems(self) -> None:
        await asyncio.gather(*[ system.stop() for system in self._create_systems() ])

    # listeners
    async def _setup_listeners(self) -> None:
        await asyncio.gather(*[ listener.setup() for listener in self._create_listeners() ])

    async def _teardown_listeners(self) -> None:
        await asyncio.gather(*[ listener.teardown() for listener in self._create_listeners() ])

    async def _start_listeners(self) -> None:
        await asyncio.gather(*[ listener.start() for listener in self._create_listeners() ])

    async def _stop_listeners(self) -> None:
        await asyncio.gather(*[ listener.stop() for listener in self._create_listeners() ])

    # gateways
    async def _setup_gateways(self) -> None:
        await asyncio.gather(*[ gateway.setup() for gateway in self._create_gateways() ])

    async def _teardown_gateways(self) -> None:
        await asyncio.gather(*[ gateway.teardown() for gateway in self._create_gateways() ])

    async def _start_gateways(self) -> None:
        await asyncio.gather(*[ gateway.start() for gateway in self._create_gateways() ])

    async def _stop_gateways(self) -> None:
        await asyncio.gather(*[ gateway.stop() for gateway in self._create_gateways() ])

    # components
    async def _setup_components(self) -> None:
        await asyncio.gather(*[ component.setup() for component in self._create_components() ])

    async def _teardown_components(self) -> None:
        await asyncio.gather(*[ component.teardown() for component in self._create_components() ])

    async def _start_components(self) -> None:
        await asyncio.gather(*[ component.start() for component in self._create_components() ])

    async def _stop_components(self) -> None:
        await asyncio.gather(*[ component.stop() for component in self._create_components() ])

    # adapters
    async def _setup_adapters(self) -> None:
        await asyncio.gather(*[ adapter.setup() for adapter in self._create_adapters() ])

    async def _teardown_adapters(self) -> None:
        await asyncio.gather(*[ adapter.teardown() for adapter in self._create_adapters() ])

    async def _start_adapters(self) -> None:
        await asyncio.gather(*[ adapter.start() for adapter in self._create_adapters() ])

    async def _stop_adapters(self) -> None:
        await asyncio.gather(*[ adapter.stop() for adapter in self._create_adapters() ])

    # webui
    async def _setup_webui(self) -> None:
        await asyncio.gather(*[ self._create_webui().setup() ])

    async def _teardown_webui(self) -> None:
        await asyncio.gather(*[ self._create_webui().teardown() ])

    async def _start_webui(self) -> None:
        await asyncio.gather(*[ self._create_webui().start() ])

    async def _stop_webui(self) -> None:
        await asyncio.gather(*[ self._create_webui().stop() ])

    # loggers
    async def _setup_loggers(self, verbose: bool = False) -> None:
        await asyncio.gather(*[ logger.setup() for logger in self._create_loggers(verbose) ])

    async def _teardown_loggers(self) -> None:
        await asyncio.gather(*[ logger.teardown() for logger in self._create_loggers() ])

    async def _start_loggers(self, verbose: bool = False) -> None:
        await asyncio.gather(*[ logger.start() for logger in self._create_loggers(verbose) ])

    async def _stop_loggers(self) -> None:
        await asyncio.gather(*[ logger.stop() for logger in self._create_loggers() ])

    # tracers
    async def _setup_tracers(self) -> None:
        await asyncio.gather(*[ tracer.setup() for tracer in self._create_tracers() ])

    async def _teardown_tracers(self) -> None:
        await asyncio.gather(*[ tracer.teardown() for tracer in self._create_tracers() ])

    async def _start_tracers(self) -> None:
        await asyncio.gather(*[ tracer.start() for tracer in self._create_tracers() ])

    async def _stop_tracers(self) -> None:
        await asyncio.gather(*[ tracer.stop() for tracer in self._create_tracers() ])

    # factories
    def _create_adapters(self) -> List[ControllerAdapterService]:
        return [
            create_controller_adapter(
                config,
                self,
                self.daemon
            )
            for config in self.config.adapters
        ]

    def _create_listeners(self) -> List[ListenerService]:
        return [
            create_listener(
                f"listener-{index}",
                config,
                self.daemon
            )
            for index, config in enumerate(self.listeners)
        ]

    def _create_gateways(self) -> List[GatewayService]:
        return [
            create_gateway(
                f"gateway-{index}",
                config,
                self.daemon
            )
            for index, config in enumerate(self.gateways)
        ]

    def _create_systems(self) -> List[SystemService]:
        return [
            create_system(
                config.id or f"system-{index}",
                config,
                self.daemon
            )
            for index, config in enumerate(self.systems)
        ]

    def _create_components(self) -> List[ComponentService]:
        global_configs = self._get_component_global_configs()
        return [
            create_component(
                component.id or "__default__",
                component,
                global_configs,
                self.daemon,
                machine_service=self._machine_service,
            )
            for component in self.components
        ]

    def _create_workflow(self, workflow_id: Optional[str]) -> Workflow:
        global_configs = self._get_component_global_configs()
        return create_workflow(*WorkflowResolver(self.workflows).resolve(workflow_id), global_configs)

    def _create_webui(self) -> ControllerWebUI:
        return create_webui(self.config.webui, self.workflows, self.components, self.daemon)

    def _create_tracers(self) -> List[TracerService]:
        return [
            create_tracer(
                f"tracer-{index}",
                config,
                self.daemon
            ) for index, config in enumerate(self.tracers)
        ]

    def _create_loggers(self, verbose: bool = False) -> List[LoggerService]:
        return [
            create_logger(
                f"logger-{index}",
                config,
                self.daemon,
                verbose
            )
            for index, config in enumerate(self.loggers or [ self._get_default_logger_config() ])
        ]

    def _get_runtime_specs(self) -> ControllerRuntimeSpecs:
        return ControllerRuntimeSpecs(
            self.config,
            self.machines,
            self.components,
            self.listeners,
            self.gateways,
            self.workflows,
            self.tracers,
            self.loggers
        )

    def _get_component_global_configs(self) -> ComponentGlobalConfigs:
        return ComponentGlobalConfigs.create(
            self.machines,
            self.components,
            self.listeners,
            self.gateways,
            self.workflows
        )

    def _get_default_logger_config(self) -> LoggerConfig:
        return ConsoleLoggerConfig(type=LoggerType.CONSOLE)

    async def _run_workflow(
        self,
        task_id: str,
        workflow_id: str,
        input: Dict[str, Any],
        on_interrupt: Optional[Callable[[List[InterruptState]], Awaitable[Any]]] = None,
        session_id: Optional[str] = None,
        metadata: Optional[Any] = None
    ) -> TaskState:
        state = TaskState(
            task_id=task_id,
            status=TaskStatus.PROCESSING,
            workflow_id=workflow_id,
            input=input,
            session_id=session_id,
            metadata=metadata
        )
        with self.task_states_lock:
            self.task_states.set(task_id, state)

        self._signal_task_state_change(task_id)
        self._notify_task_state_change(task_id)

        time_tracker = TimeTracker()

        async def _on_job_event(payload: Dict[str, Any]) -> None:
            event = JobEvent(
                task_id=task_id,
                workflow_id=payload.get("workflow_id") or workflow_id,
                job_id=payload["job_id"],
                job_type=payload["job_type"],
                event=payload["event"],
                run_id=payload.get("run_id"),
                elapsed=payload.get("elapsed"),
                input=payload.get("input"),
                output=payload.get("output"),
                error=payload.get("error"),
                next_job_id=payload.get("next_job_id"),
            )
            self._notify_job_event(event)

        async def _on_component_event(payload: Dict[str, Any]) -> None:
            event = ComponentEvent(
                task_id=task_id,
                workflow_id=payload.get("workflow_id") or workflow_id,
                job_id=payload["job_id"],
                component_id=payload["component_id"],
                component_type=payload["component_type"],
                run_id=payload["run_id"],
                event=payload["event"],
                kind=payload.get("kind"),
                elapsed=payload.get("elapsed"),
                input=payload.get("input"),
                output=payload.get("output"),
                error=payload.get("error"),
            )
            self._notify_component_event(event)

        cancellation_token = self._attach_cancellation_token(task_id)
        output: Any = None

        try:
            async def _run_workflow(workflow_id, input, interrupt_handler):
                if self._queue and not any(workflow.id == workflow_id for workflow in self.workflows):
                    return await self._queue.dispatch(task_id, workflow_id, input, interrupt_handler)

                return await self._create_workflow(workflow_id).run(
                    task_id,
                    input,
                    interrupt_handler,
                    _run_workflow,
                    cancellation_token=cancellation_token,
                    session_id=session_id,
                    metadata=metadata,
                    on_job_event=_on_job_event,
                    on_component_event=_on_component_event
                )

            interrupt_handler = self._attach_interrupt_handler(task_id, workflow_id, on_interrupt, task_metadata=metadata)
            output = await _run_workflow(workflow_id, input, interrupt_handler)
            output = await self._render_task_output(output)

            if isinstance(output, (StreamResource, StreamIterator, AsyncIterator)):
                future: asyncio.Future[Tuple[TaskStatus, Optional[str]]] = asyncio.get_running_loop().create_future()

                async def _on_stream_terminated(event: str, error: Optional[str]) -> None:
                    if event == "cancelled":
                        cancellation_token.cancel()

                    if not future.done():
                        future.set_result((TaskStatus(event), error))

                if isinstance(output, StreamResource):
                    output = TaskOutputStreamResource(output, _on_stream_terminated)
                else:
                    if isinstance(output, JobOutputStreamEncodingIterator):
                        output = TaskOutputStreamEncodingIterator(output, _on_stream_terminated)
                    else:
                        output = TaskOutputStreamIterator(output, _on_stream_terminated)

                state = TaskState(
                    task_id=task_id,
                    status=TaskStatus.STREAMING,
                    workflow_id=workflow_id,
                    output=output,
                    session_id=session_id,
                    metadata=metadata
                )

                with self.task_states_lock:
                    self.task_states.set(task_id, state)

                self._signal_task_state_change(task_id)
                self._notify_task_state_change(task_id)

                status, error = await future
                state = TaskState(
                    task_id=task_id,
                    status=status,
                    workflow_id=workflow_id,
                    error=error,
                    elapsed=time_tracker.elapsed(),
                    session_id=session_id,
                    metadata=metadata
                )
            else:
                state = TaskState(
                    task_id=task_id,
                    status=TaskStatus.COMPLETED,
                    workflow_id=workflow_id,
                    output=output,
                    elapsed=time_tracker.elapsed(),
                    session_id=session_id,
                    metadata=metadata
                )
        except asyncio.CancelledError:
            # Close the output stream so the upstream (an HTTP response, a model
            # still generating) is released. Shielded so a redundant cancel can't
            # cut the close short mid-await.
            if output is not None:
                await asyncio.shield(self._close_task_output(output))

            state = TaskState(
                task_id=task_id,
                status=TaskStatus.CANCELLED,
                workflow_id=workflow_id,
                elapsed=time_tracker.elapsed(),
                session_id=session_id,
                metadata=metadata
            )
        except Exception as e:
            logging.exception("Workflow run failed for task %s", task_id)
            state = TaskState(
                task_id=task_id,
                status=TaskStatus.FAILED,
                workflow_id=workflow_id,
                error=f"{type(e).__name__}: {e}",
                elapsed=time_tracker.elapsed(),
                session_id=session_id,
                metadata=metadata
            )
        finally:
            self._detach_interrupt_handler(task_id)
            self._detach_cancellation_token(task_id)

        with self.task_states_lock:
            self.task_states.set(task_id, state, 1 * 3600)

        self._signal_task_state_change(task_id)
        self._notify_task_state_change(task_id)

        return state

    async def _wait_for_terminal_state(self, task_id: str, include_streaming: bool = False) -> TaskState:
        if task_id not in self.task_events:
            self.task_events[task_id] = asyncio.Event()

        event = self.task_events[task_id]

        while True:
            state = self.get_task_state(task_id)

            if self._is_terminal_state(state, include_streaming):
                self.task_events.pop(task_id, None)
                await self._event_dispatcher.join(("callback", task_id))

                return state

            event.clear()
            state = self.get_task_state(task_id)

            if self._is_terminal_state(state, include_streaming):
                self.task_events.pop(task_id, None)
                await self._event_dispatcher.join(("callback", task_id))

                return state

            await event.wait()

    def _is_terminal_state(self, state: TaskState, include_streaming: bool = False) -> bool:
        if state.status in (TaskStatus.INTERRUPTED, TaskStatus.CANCELLED, TaskStatus.COMPLETED, TaskStatus.FAILED):
            return True

        if include_streaming and state.status == TaskStatus.STREAMING:
            return True

        return False

    async def _render_task_output(self, output: Any) -> Any:
        return await self._output_renderer.render(output)

    async def _close_task_output(self, output: Any) -> None:
        closer = getattr(output, "aclose", None) or getattr(output, "close", None)

        if closer is None:
            return

        try:
            await closer()
        except Exception:
            logging.warning("Failed to close task output", exc_info=True)

    def _attach_interrupt_handler(
        self,
        task_id: str,
        workflow_id: str,
        on_interrupt: Optional[Callable[[List[InterruptState]], Awaitable[Any]]] = None,
        task_metadata: Optional[Any] = None
    ) -> InterruptHandler:
        async def _callback(points: List[InterruptPoint]):
            interrupts = [
                InterruptState(
                    id=point.id,
                    job_id=point.job_id,
                    run_id=point.run_id,
                    phase=point.phase,
                    message=point.message,
                    metadata=point.metadata,
                )
                for point in points
            ]

            session_id = self.get_task_state(task_id).session_id if self.get_task_state(task_id) else None
            state = TaskState(
                task_id=task_id,
                status=TaskStatus.INTERRUPTED,
                workflow_id=workflow_id,
                interrupt=interrupts,
                session_id=session_id,
                metadata=task_metadata
            )

            with self.task_states_lock:
                self.task_states.set(task_id, state)

            self._signal_task_state_change(task_id)
            self._notify_task_state_change(task_id)

            if on_interrupt:
                answers = await on_interrupt(interrupts)

                if isinstance(answers, dict):
                    handler.resolve(task_id, answers)

        handler = InterruptHandler(_callback)
        self.interrupt_handlers[task_id] = handler

        return handler

    def _detach_interrupt_handler(self, task_id: str) -> None:
        self.interrupt_handlers.pop(task_id, None)

    def _attach_cancellation_token(self, task_id: str) -> CancellationToken:
        token = CancellationToken()
        self.cancellation_tokens[task_id] = token

        return token

    def _detach_cancellation_token(self, task_id: str) -> None:
        self.cancellation_tokens.pop(task_id, None)

    def _handle_task_failure(self, task_id: str, workflow_id: str, task: asyncio.Task) -> None:
        if task.cancelled() or task.exception() is None:
            return

        state = self.get_task_state(task_id)

        if state and state.status in (TaskStatus.CANCELLED, TaskStatus.COMPLETED, TaskStatus.FAILED):
            return

        logging.error(
            "Unhandled task exception for task %s",
            task_id,
            exc_info=task.exception(),
        )
        state = TaskState(
            task_id=task_id,
            status=TaskStatus.FAILED,
            workflow_id=workflow_id,
            error=f"{type(task.exception()).__name__}: {task.exception()}",
            session_id=state.session_id if state else None,
            metadata=state.metadata if state else None
        )

        with self.task_states_lock:
            self.task_states.set(task_id, state, 1 * 3600)

        self._signal_task_state_change(task_id)
        self._notify_task_state_change(task_id)

    def _signal_task_state_change(self, task_id: str) -> None:
        event = self.task_events.get(task_id)

        if event:
            event.set()

    def _notify_task_state_change(self, task_id: str) -> None:
        state = self.get_task_state(task_id)

        if not state:
            return

        previous_status = self._task_previous_status.get(task_id)

        if state.status in (TaskStatus.CANCELLED, TaskStatus.COMPLETED, TaskStatus.FAILED):
            self._task_previous_status.pop(task_id, None)
        else:
            self._task_previous_status[task_id] = state.status

        callback = self._task_event_callbacks.get(task_id)

        if callback:
            self._event_dispatcher.dispatch(
                ("callback", task_id),
                lambda callback=callback, state=state: self._invoke_event_callback(callback, state),
            )

        for listener in self._task_state_listeners:
            self._event_dispatcher.dispatch(
                ("task_state_listener", id(listener)),
                lambda listener=listener, task_id=task_id, state=state: self._invoke_task_state_listener(listener, task_id, state),
            )

        event = self._derive_task_event(state, previous_status)

        if event is not None:
            self._notify_task_event(event)

    def _derive_task_event(self, state: TaskState, previous_status: Optional[TaskStatus]) -> Optional[TaskEvent]:
        if state.status in (TaskStatus.PENDING, TaskStatus.CANCELLING):
            return None
        
        if state.status == TaskStatus.PROCESSING:
            if previous_status == TaskStatus.INTERRUPTED:
                event = "resumed"
            else:
                event = "started"
        else:
            event = state.status.value

        return TaskEvent(
            task_id=state.task_id,
            event=event,
            status=state.status,
            workflow_id=state.workflow_id,
            input=state.input if event in ("started", "resumed") else None,
            output=state.output,
            error=state.error,
            interrupt=state.interrupt,
            elapsed=state.elapsed,
            session_id=state.session_id,
            metadata=state.metadata,
        )

    def _notify_task_event(self, event: TaskEvent) -> None:
        callback = self._task_event_callbacks.get(event.task_id)

        if callback:
            self._event_dispatcher.dispatch(
                ("callback", event.task_id),
                lambda callback=callback, event=event: self._invoke_event_callback(callback, event),
            )

        for listener in self._task_event_listeners:
            self._event_dispatcher.dispatch(
                ("task_event_listener", id(listener)),
                lambda listener=listener, event=event: self._invoke_task_event_listener(listener, event),
            )

    async def _invoke_task_state_listener(self, listener: TaskStateListener, task_id: str, state: TaskState) -> None:
        try:
            await listener(task_id, state)
        except Exception:
            logging.warning("Task state listener error for task %s", task_id, exc_info=True)

    async def _invoke_task_event_listener(self, listener: TaskEventListener, event: TaskEvent) -> None:
        try:
            await listener(event)
        except Exception:
            logging.warning("Task event listener error for task %s", event.task_id, exc_info=True)

    def _notify_job_event(self, event: JobEvent) -> None:
        callback = self._task_event_callbacks.get(event.task_id)

        if callback:
            self._event_dispatcher.dispatch(
                ("callback", event.task_id),
                lambda callback=callback, event=event: self._invoke_event_callback(callback, event),
            )

        for listener in self._job_event_listeners:
            self._event_dispatcher.dispatch(
                ("job_event_listener", id(listener)),
                lambda listener=listener, event=event: self._invoke_job_event_listener(listener, event),
            )

    async def _invoke_job_event_listener(self, listener: JobEventListener, event: JobEvent) -> None:
        try:
            await listener(event)
        except Exception:
            logging.warning("Job event listener error for task %s job %s", event.task_id, event.job_id, exc_info=True)

    def _notify_component_event(self, event: ComponentEvent) -> None:
        callback = self._task_event_callbacks.get(event.task_id)

        if callback:
            self._event_dispatcher.dispatch(
                ("callback", event.task_id),
                lambda callback=callback, event=event: self._invoke_event_callback(callback, event),
            )

        for listener in self._component_event_listeners:
            self._event_dispatcher.dispatch(
                ("component_event_listener", id(listener)),
                lambda listener=listener, event=event: self._invoke_component_event_listener(listener, event),
            )

    async def _invoke_component_event_listener(self, listener: ComponentEventListener, event: ComponentEvent) -> None:
        try:
            await listener(event)
        except Exception:
            logging.warning("Component event listener error for task %s component %s", event.task_id, event.component_id, exc_info=True)

    async def _invoke_event_callback(self, callback: TaskEventCallback, event: Union[JobEvent, TaskState, ComponentEvent]) -> None:
        try:
            await callback(event)
        except Exception:
            logging.warning("Event callback error for task %s", event.task_id, exc_info=True)

class TaskOutputRenderer:
    async def render(self, value: Any) -> Any:
        """Normalize a workflow's final output for exposure as `TaskState.output`.

        - Top-level stream (`StreamResource`, `StreamIterator`, `AsyncIterator`) is
          passed through untouched so streaming consumers (HTTP SSE, WebUI, ...) can
          iterate chunks in real time.
        - `AtomicDict` / `AtomicList` are treated as opaque leaves so their
          subclass identity (and hooks like `__log__`) survive the traversal.
        - Top-level `dict` / `list` / `tuple` is traversed recursively; any stream
          leaf is consumed and replaced with a concrete value via `_render_element`.
          `tuple` is normalized to `list`.
        - Any other value is returned as-is.
        """
        if isinstance(value, (AtomicDict, AtomicList)):
            return value

        if isinstance(value, dict):
            return { key: await self._render_element(value) for key, value in value.items() }

        if isinstance(value, (list, tuple)):
            return [ await self._render_element(item) for item in value ]

        return value

    async def _render_element(self, value: Any) -> Any:
        if isinstance(value, (StreamIterator, AsyncIterator)):
            chunks = [ chunk async for chunk in value ]
            if isinstance(value, StreamChunkIterator) and value.is_fragmented:
                return self._join_chunks(chunks)
            return chunks

        if isinstance(value, (AtomicDict, AtomicList)):
            return value

        if isinstance(value, dict):
            return { key: await self._render_element(value) for key, value in value.items() }

        if isinstance(value, (list, tuple)):
            return [ await self._render_element(item) for item in value ]

        return value

    def _join_chunks(self, chunks: List[Any]) -> Any:
        if all(isinstance(chunk, str) for chunk in chunks):
            return "".join(chunks)

        if all(isinstance(chunk, (bytes, bytearray)) for chunk in chunks):
            return b"".join(chunks)

        return chunks
