from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Dict, List, Set, Optional, Literal, Tuple
from dataclasses import dataclass, field
from mindor.dsl.schema.component.impl.model.tasks.common import OnDemandConfig, OnDemandPriority
from mindor.core.errors import InsufficientMemoryError
from mindor.core.foundation.package.torch import is_torch_installed
from mindor.core.logger import logging
import asyncio, heapq, time

if TYPE_CHECKING:
    from .model import ModelComponent

ResidencyState = Literal[ "pending", "active" ]

# Sort key for admission queue: lower = earlier service. Negated for eviction
# order so higher priority = later eviction.
_PRIORITY_RANK: Dict[OnDemandPriority, int] = {
    OnDemandPriority.LOWEST:   2,
    OnDemandPriority.LOW:      1,
    OnDemandPriority.NORMAL:   0,
    OnDemandPriority.HIGH:    -1,
    OnDemandPriority.HIGHEST: -2,
}

_DEFAULT_ADMISSION_TIMEOUT: float = 30.0

@dataclass(frozen=True)
class DeviceDemand:
    device: str  # canonical device key (post-normalization)
    memory_bytes: int

@dataclass
class DeviceMemoryInfo:
    device: str
    total_bytes: int = 0
    reserved_bytes: int = 0
    allocated_bytes: int = 0
    free_bytes: int = 0

@dataclass
class DeviceResidency:
    component_id: str
    device: str
    memory_bytes: int
    state: ResidencyState

    def is_active_on(self, devices: List[str]) -> bool:
        return self.device in devices and self.state == "active"

@dataclass(order=True)
class PendingRequest:
    priority_key: Tuple[int, float]
    requester_id: str = field(compare=False)
    devices: Tuple[str, ...] = field(compare=False)
    future: asyncio.Future = field(compare=False)

class ModelResidencyManager:
    def __init__(self):
        self._components: Dict[str, ModelComponent] = {}
        self._residency_ledger: Dict[str, List[DeviceResidency]] = {}
        self._cooldown_history: Dict[str, float] = {}
        self._pending_requests: List[PendingRequest] = []
        self._preloading: Set[str] = set()
        self._residency_lock: asyncio.Lock = asyncio.Lock()
        self._state_events: Dict[str, asyncio.Event] = {}

    def register(self, component: ModelComponent) -> None:
        if component.id in self._components:
            logging.warning(f"Component '{component.id}' already registered with residency manager")

            return

        self._components[component.id] = component

    def unregister(self, component_id: str) -> None:
        if component_id not in self._components:
            return

        if component_id in self._residency_ledger:
            logging.warning(
                f"Component '{component_id}' unregistered with reservation still present; "
                f"keeping it to avoid double-allocation of unreleased memory"
            )

        del self._components[component_id]
        self._cooldown_history.pop(component_id, None)
        self._preloading.discard(component_id)

    async def request_residency(
        self,
        component: ModelComponent,
        demands: List[DeviceDemand],
        priority: OnDemandPriority,
    ) -> None:
        if component.id not in self._components:
            raise RuntimeError(f"Component '{component.id}' not registered with residency manager")

        if not demands:
            raise ValueError(f"Component '{component.id}': demands must be non-empty")

        for demand in demands:
            self._state_events.setdefault(demand.device, asyncio.Event())

        admission_timeout = self._admission_timeout(component)
        deadline = time.monotonic() + admission_timeout
        request = PendingRequest(
            priority_key=(_PRIORITY_RANK[priority], time.monotonic()),
            requester_id=component.id,
            devices=tuple(demand.device for demand in demands),
            future=asyncio.get_running_loop().create_future(),
        )
        heapq.heappush(self._pending_requests, request)
        starvation_logged = False

        try:
            while True:
                time_left = deadline - time.monotonic()

                if time_left <= 0:
                    raise InsufficientMemoryError(
                        f"Component '{component.id}': admission timeout"
                    )

                if not starvation_logged and time_left < admission_timeout / 2:
                    logging.warning(
                        f"Component '{component.id}': admission wait > "
                        f"{admission_timeout / 2:.1f}s (possible starvation)"
                    )
                    starvation_logged = True

                # Snapshot before any await so later wakes land on events we hold,
                # not on fresh replacements installed by _wake_device.
                state_events = tuple(self._state_events[device] for device in request.devices)

                # Yield to any higher-priority request that queued ahead of us.
                # Checked every iteration so a late-arriving HIGH preempts a NORMAL
                # that's already in the reservation loop.
                if self._pending_requests[0] is not request:
                    await self._sleep_until_state_change(state_events, time_left)

                    continue

                async with self._residency_lock:
                    devices = self._find_insufficient_devices(demands)

                    if not devices:
                        self._register_reservations(component.id, demands)

                        return

                    now = time.monotonic()
                    eviction_plan = {
                        device: self._get_eviction_candidates(component, device, now)
                        for device in devices
                    }
                    earliest_wake_time = self._earliest_protection_expiry(devices, now)

                # Eviction runs without _residency_lock so the candidate can take
                # its own _lifecycle_lock without lock inversion.
                should_retry = False

                for device, candidate_ids in eviction_plan.items():
                    for candidate_id in candidate_ids:
                        candidate = self._components.get(candidate_id)

                        if candidate is None:
                            continue

                        try:
                            evicted = await candidate.evict()
                        except BaseException as e:
                            logging.warning(f"Evicting candidate '{candidate_id}' failed: {e}")

                            continue

                        if not evicted:
                            continue

                        should_retry = True

                        async with self._residency_lock:
                            if not self._find_insufficient_devices(demands):
                                self._register_reservations(component.id, demands)

                                return

                if should_retry:
                    continue

                wait_until = min(earliest_wake_time, deadline) if earliest_wake_time is not None else deadline
                wait_budget = wait_until - time.monotonic()

                if wait_budget > 0:
                    await self._sleep_until_state_change(state_events, wait_budget)
        finally:
            try:
                self._pending_requests.remove(request)
                heapq.heapify(self._pending_requests)
            except ValueError:
                pass

            for device in request.devices:
                self._wake_device(device)

    def confirm_residency(self, component_id: str) -> None:
        reservations = self._residency_ledger.get(component_id)

        if not reservations:
            logging.warning(f"confirm_residency('{component_id}') but no reservation exists")

            return

        for reservation in reservations:
            reservation.state = "active"
            self._wake_device(reservation.device)

    def release_residency(self, component_id: str) -> None:
        reservations = self._residency_ledger.pop(component_id, None)

        if not reservations:
            return

        self._cooldown_history[component_id] = time.monotonic()

        for reservation in reservations:
            self._wake_device(reservation.device)

    def has_reservation(self, component_id: str) -> bool:
        return component_id in self._residency_ledger

    def set_preloading(self, component_id: str) -> None:
        self._preloading.add(component_id)

    def clear_preloading(self, component_id: str) -> None:
        self._preloading.discard(component_id)

    def notify_component_idle(self, component_id: str) -> None:
        """Report that a component just became idle (action count returned to zero).

        Any admission waiters queued on devices this component holds are woken
        so they can re-check whether the now-evictable component unblocks them.
        """
        reservations = self._residency_ledger.get(component_id, [])

        for reservation in reservations:
            self._wake_device(reservation.device)

    async def force_evict_all(self, component: ModelComponent) -> None:
        reservations = self._residency_ledger.get(component.id, [])
        target_devices = { reservation.device for reservation in reservations }

        if not target_devices:
            return

        async with self._residency_lock:
            victim_ids: List[str] = []

            for candidate_id, candidate_reservations in self._residency_ledger.items():
                if candidate_id == component.id:
                    continue

                if any(reservation.device in target_devices for reservation in candidate_reservations):
                    victim_ids.append(candidate_id)

        for victim_id in victim_ids:
            victim = self._components.get(victim_id)

            if victim is None:
                continue

            try:
                await victim.evict()
            except BaseException as e:
                logging.warning(f"force_evict_all: evicting '{victim_id}' raised {e}")

    def normalize_device(self, device: str) -> str:
        """Resolve 'auto' / 'cuda' / 'cuda:N' / 'mps' / 'cpu' to a canonical device key."""
        if device == "auto":
            if is_torch_installed():
                import torch

                if torch.cuda.is_available():
                    return "cuda:0"

                if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                    return "mps"

            return "cpu"

        if device == "cuda" and is_torch_installed():
            import torch

            if torch.cuda.is_available():
                return f"cuda:{torch.cuda.current_device()}"

        return device

    async def dispose(self) -> None:
        for request in self._pending_requests:
            if not request.future.done():
                request.future.set_exception(
                    InsufficientMemoryError("Residency manager disposed while request pending")
                )

        self._pending_requests.clear()

        if self._residency_ledger:
            remaining_ids = list(self._residency_ledger.keys())
            logging.warning(
                f"Residency manager dispose: {len(remaining_ids)} entries still in ledger: {remaining_ids}"
            )

    def _register_reservations(self, component_id: str, demands: List[DeviceDemand]) -> None:
        self._residency_ledger[component_id] = [
            DeviceResidency(
                component_id=component_id,
                device=demand.device,
                memory_bytes=demand.memory_bytes,
                state="pending",
            )
            for demand in demands
        ]

    def _find_insufficient_devices(self, demands: List[DeviceDemand]) -> List[str]:
        """Return the subset of devices whose free memory can't satisfy the demand.

        Devices without a queryable capacity (cpu, mps) are treated as unbounded —
        only cuda devices are tracked for admission. Reservations are still recorded
        in the ledger for all devices so eviction/stats work uniformly.
        """
        devices: List[str] = []

        for demand in demands:
            if self._query_total_memory(demand.device) == 0:
                continue

            if self._get_device_memory(demand.device).free_bytes < demand.memory_bytes:
                devices.append(demand.device)

        return devices

    def _get_eviction_candidates(self, component: ModelComponent, device: str, now: float) -> List[str]:
        """Return eligible candidate ids on this device, ordered by (lowest priority first, LRU within tie)."""
        # Import deferred to avoid circular import with lifecycle.py.
        from .lifecycle import ModelLifecycleState

        candidates: List[Tuple[int, float, str]] = []

        for candidate_id, reservations in self._residency_ledger.items():
            if candidate_id == component.id:
                continue

            if not any(reservation.is_active_on([ device ]) for reservation in reservations):
                continue

            candidate = self._components.get(candidate_id)

            if candidate is None:
                continue

            if candidate.lifecycle_state != ModelLifecycleState.LOADED:
                continue

            if candidate.model_in_use_count > 0:
                continue

            if not isinstance(candidate.on_demand_config, OnDemandConfig):
                continue

            if candidate_id in self._preloading:
                continue

            last_unloaded_time = self._cooldown_history.get(candidate_id)

            if last_unloaded_time is not None and now < last_unloaded_time + candidate.cooldown_period:
                continue

            last_used_time = candidate.last_used_time

            if last_used_time is not None and now < last_used_time + candidate.eviction_grace_period:
                continue

            # Negated rank so LOWEST (rank 2) sorts first for eviction; LRU within tie.
            sort_key = -_PRIORITY_RANK[candidate.on_demand_config.priority]
            lru_key = last_used_time if last_used_time is not None else 0.0
            candidates.append((sort_key, lru_key, candidate_id))

        candidates.sort()

        return [ candidate_id for _, _, candidate_id in candidates ]

    def _earliest_protection_expiry(self, devices: List[str], now: float) -> Optional[float]:
        """Earliest monotonic time at which some protected candidate on any of
        these devices becomes evictable. Only cooldown/grace are time-based —
        in-use waits are unblocked via notify_component_idle when the component
        returns to idle.
        """
        # Import deferred to avoid circular import with lifecycle.py.
        from .lifecycle import ModelLifecycleState

        earliest: Optional[float] = None

        for candidate_id, reservations in self._residency_ledger.items():
            if not any(reservation.is_active_on(devices) for reservation in reservations):
                continue

            candidate = self._components.get(candidate_id)

            if candidate is None or not isinstance(candidate.on_demand_config, OnDemandConfig):
                continue

            if candidate.lifecycle_state != ModelLifecycleState.LOADED:
                continue

            if candidate.model_in_use_count > 0:
                continue

            # A candidate becomes evictable only once both grace and cooldown end.
            candidate_expiry: Optional[float] = None
            last_used = candidate.last_used_time

            if last_used is not None:
                candidate_expiry = last_used + candidate.eviction_grace_period

            last_unloaded = self._cooldown_history.get(candidate_id)

            if last_unloaded is not None:
                cooldown_expiry = last_unloaded + candidate.cooldown_period

                if candidate_expiry is None or cooldown_expiry > candidate_expiry:
                    candidate_expiry = cooldown_expiry

            if candidate_expiry is not None and candidate_expiry > now:
                if earliest is None or candidate_expiry < earliest:
                    earliest = candidate_expiry

        return earliest

    def _get_device_memory(self, device: str) -> DeviceMemoryInfo:
        """Compute device memory from the residency ledger."""
        reserved_bytes = 0

        for reservations in self._residency_ledger.values():
            for reservation in reservations:
                if reservation.device == device:
                    reserved_bytes += reservation.memory_bytes

        total_bytes = self._query_total_memory(device)
        allocated_bytes = self._query_allocated_memory(device)
        free_bytes = max(0, total_bytes - reserved_bytes) if total_bytes > 0 else 0

        return DeviceMemoryInfo(
            device=device,
            total_bytes=total_bytes,
            reserved_bytes=reserved_bytes,
            allocated_bytes=allocated_bytes,
            free_bytes=free_bytes,
        )

    def _query_total_memory(self, device: str) -> int:
        if not device.startswith("cuda"):
            return 0

        if not is_torch_installed():
            return 0

        try:
            import torch

            if not torch.cuda.is_available():
                return 0

            index = int(device.split(":", 1)[1]) if ":" in device else torch.cuda.current_device()

            return int(torch.cuda.get_device_properties(index).total_memory)
        except BaseException:
            return 0

    def _query_allocated_memory(self, device: str) -> int:
        if not device.startswith("cuda") or not is_torch_installed():
            return 0

        try:
            import torch

            if not torch.cuda.is_available():
                return 0

            if ":" in device:
                index = int(device.split(":", 1)[1])
            else:
                index = torch.cuda.current_device()

            return int(torch.cuda.memory_allocated(index))
        except BaseException:
            return 0

    def _admission_timeout(self, component: ModelComponent) -> float:
        if isinstance(component.on_demand_config, OnDemandConfig):
            return component.admission_timeout

        return _DEFAULT_ADMISSION_TIMEOUT

    async def _sleep_until_state_change(self, events: Tuple[asyncio.Event, ...], time_left: float) -> None:
        """Wait until any of the given device events signals a state change, bounded by time_left."""
        waiters = [ asyncio.create_task(event.wait()) for event in events ]

        try:
            await asyncio.wait(waiters, timeout=time_left, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in waiters:
                if not task.done():
                    task.cancel()

    def _wake_device(self, device: str) -> None:
        """Wake admission waiters sleeping on this device's state event."""
        event = self._state_events.get(device)

        if event is not None:
            event.set()
            self._state_events[device] = asyncio.Event()
