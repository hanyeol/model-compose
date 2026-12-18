from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Callable, List, Optional
from enum import Enum
from mindor.dsl.schema.component.impl.model.tasks.common import OnDemandConfig, OnDemandPriority
from mindor.core.foundation.variable.time import parse_time
from mindor.core.foundation.variable.size import parse_size
from mindor.core.logger import logging
from .base import ModelTaskDriver
from .residency import DeviceDemand, ModelResidencyManager
import asyncio, time

if TYPE_CHECKING:
    from .model import ModelComponent

class ModelLifecycleState(str, Enum):
    UNLOADED  = "unloaded"
    LOADING   = "loading"
    LOADED    = "loaded"
    UNLOADING = "unloading"
    ERROR     = "error"

class ModelLifecycleManager:
    """Owns load state, residency admission, and idle-timer lifecycle for a ModelComponent.

    ``ModelComponent`` is a thin façade over this manager + the base action-count
    plumbing; the manager coordinates driver.load_model/unload_model calls with
    the residency manager (admission + eviction + cooldown) and runs the
    time-based idle unload timer.
    """

    def __init__(
        self,
        component: ModelComponent,
        driver: ModelTaskDriver,
        on_demand: Optional[OnDemandConfig],
        model_residency_manager: Optional[ModelResidencyManager],
        action_count: Callable[[], int],
    ):
        self._component = component
        self._driver = driver
        self._on_demand: Optional[OnDemandConfig] = on_demand
        self._model_residency_manager: Optional[ModelResidencyManager] = model_residency_manager
        self._action_count = action_count

        if on_demand is not None:
            self._idle_timeout: float = parse_time(on_demand.idle_timeout)
            self._cooldown_period: float = parse_time(on_demand.cooldown_period)
            self._eviction_grace_period: float = parse_time(on_demand.eviction_grace_period)
            self._admission_timeout: float = parse_time(on_demand.admission_timeout)
        else:
            self._idle_timeout: float = 0.0
            self._cooldown_period: float = 0.0
            self._eviction_grace_period: float = 0.0
            self._admission_timeout: float = 0.0

        self._state: ModelLifecycleState = ModelLifecycleState.UNLOADED
        self._last_used_time: Optional[float] = None

        self._state_lock: asyncio.Lock = asyncio.Lock()
        self._lifecycle_lock: asyncio.Lock = asyncio.Lock()

        self._idle_timer_task: Optional[asyncio.Task] = None
        self._stopping: bool = False

    @property
    def state(self) -> ModelLifecycleState:
        return self._state

    @property
    def last_used_time(self) -> Optional[float]:
        return self._last_used_time

    @property
    def on_demand_config(self) -> Optional[OnDemandConfig]:
        return self._on_demand

    @property
    def cooldown_period(self) -> float:
        return self._cooldown_period

    @property
    def eviction_grace_period(self) -> float:
        return self._eviction_grace_period

    @property
    def admission_timeout(self) -> float:
        return self._admission_timeout

    async def start(self) -> None:
        """Called from ModelComponent._start() after the driver has started."""
        self._stopping = False

        if self._model_residency_manager is not None:
            self._model_residency_manager.register(self._component)

        if self._component.config.preload:
            await self._preload()
        else:
            logging.info(f"Component '{self._component.id}': model will be loaded on demand")

    async def stop(self) -> None:
        """Called from ModelComponent._stop() before the driver is stopped."""
        self._stopping = True

        self._cancel_idle_timer()

        async with self._lifecycle_lock:
            if self._driver.model_loaded:
                try:
                    await self._driver.unload_model()
                    cleanup_ok = True
                except BaseException as e:
                    logging.exception(f"Component '{self._component.id}': stop unload failed: {e}")

                    cleanup_ok = False

                if cleanup_ok and self._model_residency_manager is not None:
                    self._model_residency_manager.release_residency(self._component.id)

                async with self._state_lock:
                    self._state = ModelLifecycleState.UNLOADED if cleanup_ok else ModelLifecycleState.ERROR

        if self._model_residency_manager is not None:
            self._model_residency_manager.unregister(self._component.id)

    async def prepare(self) -> None:
        """Make the model ready to serve the caller's action.

        Covers the canonical admission flow for the in-process path: fast
        return when already LOADED, defensive recovery from ERROR, and a single
        load attempt gated by the residency manager when demands are declared.
        """
        manager = self._model_residency_manager
        use_residency = manager is not None and bool(self._component.config.demands)

        while True:
            async with self._state_lock:
                if self._state == ModelLifecycleState.LOADED:
                    self._cancel_idle_timer()

                    return

            async with self._lifecycle_lock:
                async with self._state_lock:
                    current = self._state

                if current == ModelLifecycleState.LOADED:
                    continue

                if current == ModelLifecycleState.ERROR:
                    await self._recover_from_error(manager)

                if use_residency:
                    await manager.request_residency(
                        self._component,
                        self._build_demands(),
                        self._on_demand_priority(),
                    )

                async with self._state_lock:
                    self._state = ModelLifecycleState.LOADING

                load_started = time.monotonic()

                try:
                    await self._driver.load_model()

                    if manager is not None and manager.has_reservation(self._component.id):
                        manager.confirm_residency(self._component.id)

                    async with self._state_lock:
                        self._state = ModelLifecycleState.LOADED
                        self._last_used_time = time.monotonic()
                        self._cancel_idle_timer()

                    logging.info(
                        f"Component '{self._component.id}': model loaded in "
                        f"{time.monotonic() - load_started:.1f}s"
                    )

                    return
                except BaseException:
                    await self._on_load_failure(manager)

                    raise

    async def evict(self) -> bool:
        """Return True if the model was unloaded (or was already UNLOADED),
        False if the component is in use and cannot be evicted.
        """
        if self._action_count() > 0:
            return False

        async with self._lifecycle_lock:
            async with self._state_lock:
                if self._action_count() > 0:
                    return False

                if self._state == ModelLifecycleState.UNLOADED:
                    return True

                if self._state not in (ModelLifecycleState.LOADED, ModelLifecycleState.ERROR):
                    return False

                self._state = ModelLifecycleState.UNLOADING

            self._cancel_idle_timer()

            try:
                await self._driver.unload_model()
            except BaseException:
                async with self._state_lock:
                    self._state = ModelLifecycleState.ERROR

                raise

            if self._model_residency_manager is not None:
                self._model_residency_manager.release_residency(self._component.id)

            async with self._state_lock:
                self._state = ModelLifecycleState.UNLOADED

            logging.info(f"Component '{self._component.id}': model unloaded")

            return True

    def on_action_count_changed(self, count: int) -> None:
        """Called by ModelComponent whenever the base action counter moves.

        Only the time-based idle unload policy depends on this; state does not
        change because LOADED already covers "sitting in memory", whether or
        not a request is currently running.
        """
        if self._stopping:
            return

        if count > 0:
            self._cancel_idle_timer()

            return

        if self._state != ModelLifecycleState.LOADED:
            return

        self._last_used_time = time.monotonic()

        if self._on_demand is not None and self._idle_timeout > 0:
            self._schedule_idle_timer(self._idle_timeout)

        if self._model_residency_manager is not None:
            self._model_residency_manager.notify_component_idle(self._component.id)

    async def _preload(self) -> None:
        manager = self._model_residency_manager
        use_residency = manager is not None and bool(self._component.config.demands)

        if use_residency:
            manager.set_preloading(self._component.id)

        try:
            async with self._lifecycle_lock:
                if use_residency:
                    await manager.request_residency(
                        self._component,
                        self._build_demands(),
                        self._on_demand_priority(),
                    )

                async with self._state_lock:
                    self._state = ModelLifecycleState.LOADING

                load_started = time.monotonic()

                try:
                    await self._driver.load_model()

                    if use_residency:
                        manager.confirm_residency(self._component.id)

                    async with self._state_lock:
                        self._state = ModelLifecycleState.LOADED
                        self._last_used_time = time.monotonic()

                    logging.info(
                        f"Component '{self._component.id}': model preloaded in "
                        f"{time.monotonic() - load_started:.1f}s"
                    )

                    if self._on_demand is not None and self._idle_timeout > 0:
                        self._schedule_idle_timer(self._idle_timeout)
                except BaseException:
                    await self._on_load_failure(manager)

                    raise
        finally:
            if use_residency:
                manager.clear_preloading(self._component.id)

    async def _recover_from_error(self, manager: Optional[ModelResidencyManager]) -> None:
        try:
            await self._driver.unload_model()
            cleanup_ok = True
        except BaseException as e:
            logging.warning(f"Component '{self._component.id}': ERROR recovery unload raised {e}")

            cleanup_ok = False

        if not cleanup_ok:
            raise RuntimeError(f"Component '{self._component.id}': ERROR recovery failed")

        if manager is not None:
            manager.release_residency(self._component.id)

        async with self._state_lock:
            self._state = ModelLifecycleState.UNLOADED

    async def _on_load_failure(self, manager: Optional[ModelResidencyManager]) -> None:
        cleanup_ok = await self._cleanup_partial_load()

        async with self._state_lock:
            if cleanup_ok:
                if manager is not None:
                    manager.release_residency(self._component.id)

                self._state = ModelLifecycleState.UNLOADED
            else:
                self._state = ModelLifecycleState.ERROR

    async def _cleanup_partial_load(self) -> bool:
        """Returns True only when cleanup actually ran without raising — the
        caller uses this to decide whether to release the reservation.
        """
        try:
            await self._driver.unload_model()

            return True
        except BaseException as e:
            logging.warning(
                f"Component '{self._component.id}': cleanup after failed load raised {e}; "
                f"keeping reservation"
            )

            return False

    def _schedule_idle_timer(self, timeout: float) -> None:
        self._idle_timer_task = asyncio.create_task(
            self._idle_timer_callback(timeout),
            name=f"model-idle-timer:{self._component.id}",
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

        if self._stopping or self._action_count() > 0:
            return

        logging.info(f"Component '{self._component.id}': idle timeout reached, evicting model")

        try:
            await self.evict()
        except BaseException as e:
            logging.exception(f"Component '{self._component.id}': idle eviction failed: {e}")

    def _build_demands(self) -> List[DeviceDemand]:
        specs = self._component.config.demands or []
        manager = self._model_residency_manager

        return [
            DeviceDemand(
                device=manager.normalize_device(spec.device) if manager is not None else spec.device,
                memory_bytes=parse_size(spec.memory),
            )
            for spec in specs
        ]

    def _on_demand_priority(self) -> OnDemandPriority:
        if self._on_demand is not None:
            return self._on_demand.priority

        return OnDemandPriority.NORMAL
