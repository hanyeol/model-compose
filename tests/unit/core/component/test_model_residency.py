"""Smoke tests for ModelResidencyManager.

Exercises the admission queue, eviction policy, and reservation ledger using a
``FakeComponent`` that records ``evict`` calls. Tests are grouped by scenario
(happy path, eviction, admission timeout, protection windows, priority, bulk
force-evict, dispose).
"""

from __future__ import annotations

import asyncio
from typing import List, Optional

import pytest

from mindor.core.component.services.model.lifecycle import ModelLifecycleState
from mindor.core.component.services.model.residency import (
    DeviceDemand,
    ModelResidencyManager,
    ResidencyEntry,
)
from mindor.core.errors import InsufficientMemoryError
from mindor.core.foundation.variable.time import parse_time
from mindor.dsl.schema.component.impl.model.tasks.common import (
    OnDemandConfig,
    OnDemandPriority,
)


class _FakeConfig:
    def __init__(self, device: str = "cpu") -> None:
        self.device = device


class FakeComponent:
    """Minimal duck-typed ModelComponent for residency manager tests."""

    def __init__(
        self,
        component_id: str,
        *,
        device: str = "cpu",
        priority: OnDemandPriority = OnDemandPriority.NORMAL,
        idle_timeout: str = "300s",
        cooldown_period: str = "30s",
        eviction_grace_period: str = "10s",
        admission_timeout: str = "1s",
        on_demand: bool = True,
        in_use_count: int = 0,
        last_used_time: Optional[float] = None,
        lifecycle_state: ModelLifecycleState = ModelLifecycleState.LOADED,
        evict_result: bool = True,
        evict_raises: Optional[BaseException] = None,
    ) -> None:
        self.id = component_id
        self.config = _FakeConfig(device=device)
        self.lifecycle_state = lifecycle_state
        self.model_in_use_count = in_use_count
        self.last_used_time = last_used_time
        if on_demand:
            self.on_demand_config = OnDemandConfig(
                priority=priority,
                idle_timeout=idle_timeout,
                cooldown_period=cooldown_period,
                eviction_grace_period=eviction_grace_period,
                admission_timeout=admission_timeout,
            )
            self.cooldown_period = parse_time(cooldown_period)
            self.eviction_grace_period = parse_time(eviction_grace_period)
            self.admission_timeout = parse_time(admission_timeout)
        else:
            self.on_demand_config = None
            self.cooldown_period = 0.0
            self.eviction_grace_period = 0.0
            self.admission_timeout = 0.0
        self.evict_calls: int = 0
        self._evict_result = evict_result
        self._evict_raises = evict_raises

    async def evict(self) -> bool:
        self.evict_calls += 1

        if self._evict_raises is not None:
            raise self._evict_raises

        if self._evict_result:
            # Clear any residency entry the manager still holds for this
            # component — in real ModelComponent.evict() this is done by
            # calling manager.release_residency(self.id). Tests inject the
            # manager via ``_test_bind_manager`` so evict() can mimic that.
            manager = getattr(self, "_test_manager", None)

            if manager is not None:
                manager.release_residency(self.id)

        return self._evict_result


def _bind(manager: ModelResidencyManager, component: FakeComponent) -> None:
    component._test_manager = manager  # type: ignore[attr-defined]
    manager.register(component)


def _preload_component(
    manager: ModelResidencyManager,
    component: FakeComponent,
    memory_bytes: int,
    *,
    confirm: bool = True,
) -> None:
    """Register + preload a reservation on the component's config.device."""
    _bind(manager, component)
    manager._residency_ledger[component.id] = [
        ResidencyEntry(
            component_id=component.id,
            device=component.config.device,
            memory_bytes=memory_bytes,
            state="active" if confirm else "pending",
        )
    ]


def _demand(device: str, memory_bytes: int) -> DeviceDemand:
    return DeviceDemand(device=device, memory_bytes=memory_bytes)


@pytest.mark.asyncio
async def test_register_and_unregister_tracks_component():
    manager = ModelResidencyManager()
    c = FakeComponent("a")

    manager.register(c)

    assert "a" in manager._components
    assert not manager.has_reservation("a")

    manager.unregister("a")

    assert "a" not in manager._components


@pytest.mark.asyncio
async def test_request_residency_happy_path_with_free_memory():
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 24 * 1024 * 1024 * 1024  # 24 GiB
    c = FakeComponent("a")
    _bind(manager, c)

    await manager.request_residency(
        c, [_demand("cpu", 4 * 1024 * 1024 * 1024)], OnDemandPriority.NORMAL
    )

    assert manager.has_reservation("a")
    assert manager._residency_ledger["a"][0].state == "pending"

    manager.confirm_residency("a")
    assert manager._residency_ledger["a"][0].state == "active"

    manager.release_residency("a")
    assert not manager.has_reservation("a")
    assert "a" in manager._cooldown_history


@pytest.mark.asyncio
async def test_request_residency_evicts_candidate_to_make_room():
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 16

    victim = FakeComponent("victim", eviction_grace_period="0s", cooldown_period="0s")
    _preload_component(manager, victim, memory_bytes=10)

    requester = FakeComponent("requester", eviction_grace_period="0s", cooldown_period="0s")
    _bind(manager, requester)

    await manager.request_residency(
        requester, [_demand("cpu", 12)], OnDemandPriority.NORMAL
    )

    assert victim.evict_calls == 1
    assert not manager.has_reservation("victim")
    assert manager.has_reservation("requester")


@pytest.mark.asyncio
async def test_request_residency_admission_timeout_when_no_candidates():
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 16

    blocker = FakeComponent("blocker", on_demand=False)
    _preload_component(manager, blocker, memory_bytes=16)

    requester = FakeComponent("requester", admission_timeout="200ms")
    _bind(manager, requester)

    with pytest.raises(InsufficientMemoryError):
        await manager.request_residency(
            requester, [_demand("cpu", 8)], OnDemandPriority.NORMAL
        )

    assert not manager.has_reservation("requester")
    assert blocker.evict_calls == 0


@pytest.mark.asyncio
async def test_cooldown_protects_recently_unloaded_candidate():
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 16

    victim = FakeComponent("victim", cooldown_period="10s", eviction_grace_period="0s")
    _preload_component(manager, victim, memory_bytes=10)
    manager._cooldown_history["victim"] = asyncio.get_running_loop().time()
    manager._residency_ledger["victim"] = [ResidencyEntry("victim", "cpu", 10, "active")]

    requester = FakeComponent("requester", admission_timeout="200ms")
    _bind(manager, requester)

    with pytest.raises(InsufficientMemoryError):
        await manager.request_residency(
            requester, [_demand("cpu", 12)], OnDemandPriority.NORMAL
        )

    assert victim.evict_calls == 0


@pytest.mark.asyncio
async def test_eviction_grace_period_protects_recently_loaded_candidate():
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 16

    import time as _time

    victim = FakeComponent(
        "victim",
        eviction_grace_period="10s",
        cooldown_period="0s",
        last_used_time=_time.monotonic(),
    )
    _preload_component(manager, victim, memory_bytes=10)

    requester = FakeComponent("requester", admission_timeout="200ms")
    _bind(manager, requester)

    with pytest.raises(InsufficientMemoryError):
        await manager.request_residency(
            requester, [_demand("cpu", 12)], OnDemandPriority.NORMAL
        )

    assert victim.evict_calls == 0


@pytest.mark.asyncio
async def test_in_use_candidate_is_not_evicted():
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 16

    victim = FakeComponent(
        "victim",
        in_use_count=1,
        # lifecycle_state LOADED + in_use_count > 0 ↔ previous IN_USE
        lifecycle_state=ModelLifecycleState.LOADED,
        eviction_grace_period="0s",
        cooldown_period="0s",
    )
    _preload_component(manager, victim, memory_bytes=10)

    requester = FakeComponent("requester", admission_timeout="200ms")
    _bind(manager, requester)

    with pytest.raises(InsufficientMemoryError):
        await manager.request_residency(
            requester, [_demand("cpu", 12)], OnDemandPriority.NORMAL
        )

    assert victim.evict_calls == 0


@pytest.mark.asyncio
async def test_preloading_components_are_not_eviction_candidates():
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 16

    victim = FakeComponent("victim", eviction_grace_period="0s", cooldown_period="0s")
    _preload_component(manager, victim, memory_bytes=10)
    manager.set_preloading("victim")

    requester = FakeComponent("requester", admission_timeout="200ms")
    _bind(manager, requester)

    with pytest.raises(InsufficientMemoryError):
        await manager.request_residency(
            requester, [_demand("cpu", 12)], OnDemandPriority.NORMAL
        )

    assert victim.evict_calls == 0

    manager.clear_preloading("victim")
    requester2 = FakeComponent("requester2", admission_timeout="500ms", eviction_grace_period="0s", cooldown_period="0s")
    _bind(manager, requester2)

    await manager.request_residency(
        requester2, [_demand("cpu", 12)], OnDemandPriority.NORMAL
    )

    assert victim.evict_calls == 1
    assert manager.has_reservation("requester2")


@pytest.mark.asyncio
async def test_lowest_priority_is_evicted_first():
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 20

    import time as _time
    now = _time.monotonic()

    high = FakeComponent(
        "high",
        priority=OnDemandPriority.HIGH,
        eviction_grace_period="0s",
        cooldown_period="0s",
        last_used_time=now - 100,  # oldest, but highest priority
    )
    low = FakeComponent(
        "low",
        priority=OnDemandPriority.LOW,
        eviction_grace_period="0s",
        cooldown_period="0s",
        last_used_time=now,
    )
    _preload_component(manager, high, memory_bytes=10)
    _preload_component(manager, low, memory_bytes=10)

    requester = FakeComponent("requester", admission_timeout="500ms", eviction_grace_period="0s", cooldown_period="0s")
    _bind(manager, requester)

    await manager.request_residency(
        requester, [_demand("cpu", 10)], OnDemandPriority.NORMAL
    )

    assert low.evict_calls == 1
    assert high.evict_calls == 0
    assert not manager.has_reservation("low")
    assert manager.has_reservation("high")
    assert manager.has_reservation("requester")


@pytest.mark.asyncio
async def test_lru_within_same_priority_evicts_older_first():
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 20

    import time as _time
    now = _time.monotonic()

    older = FakeComponent(
        "older",
        priority=OnDemandPriority.NORMAL,
        eviction_grace_period="0s",
        cooldown_period="0s",
        last_used_time=now - 100,
    )
    newer = FakeComponent(
        "newer",
        priority=OnDemandPriority.NORMAL,
        eviction_grace_period="0s",
        cooldown_period="0s",
        last_used_time=now,
    )
    _preload_component(manager, older, memory_bytes=10)
    _preload_component(manager, newer, memory_bytes=10)

    requester = FakeComponent("requester", admission_timeout="500ms", eviction_grace_period="0s", cooldown_period="0s")
    _bind(manager, requester)

    await manager.request_residency(
        requester, [_demand("cpu", 10)], OnDemandPriority.NORMAL
    )

    assert older.evict_calls == 1
    assert newer.evict_calls == 0


@pytest.mark.asyncio
async def test_admission_queue_serves_high_priority_first():
    """Contended single-slot device: the higher-admission-priority request
    should take the slot even though NORMAL entered the queue first.
    """
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 10

    blocker = FakeComponent("blocker", on_demand=False)
    _preload_component(manager, blocker, memory_bytes=10)

    normal = FakeComponent("normal", admission_timeout="1s")
    high = FakeComponent("high", admission_timeout="1s")
    _bind(manager, normal)
    _bind(manager, high)

    async def _request(comp: FakeComponent, priority: OnDemandPriority) -> str:
        try:
            await manager.request_residency(
                comp, [_demand("cpu", 10)], priority
            )
            return comp.id
        except InsufficientMemoryError:
            return f"{comp.id}:timeout"

    normal_task = asyncio.create_task(_request(normal, OnDemandPriority.NORMAL))
    await asyncio.sleep(0.05)
    high_task = asyncio.create_task(_request(high, OnDemandPriority.HIGH))
    await asyncio.sleep(0.05)

    manager.release_residency("blocker")

    results: List[str] = []
    for coro in asyncio.as_completed([normal_task, high_task], timeout=5):
        results.append(await coro)

    assert "high" in results
    assert "normal:timeout" in results
    assert manager.has_reservation("high")
    assert not manager.has_reservation("normal")


@pytest.mark.asyncio
async def test_multi_device_demands_require_all_devices_free():
    """A request asking for cuda:0 and cpu simultaneously only succeeds when
    both devices have enough free memory.
    """
    manager = ModelResidencyManager()

    def _total(device: str) -> int:
        return 10 if device == "cuda:0" else 4

    manager._query_total_memory = _total

    # Fill cuda:0 with an evictable victim; leave cpu empty.
    victim = FakeComponent(
        "victim",
        device="cuda:0",
        eviction_grace_period="0s",
        cooldown_period="0s",
    )
    _preload_component(manager, victim, memory_bytes=10)

    requester = FakeComponent("requester", device="cuda:0", admission_timeout="500ms", eviction_grace_period="0s", cooldown_period="0s")
    _bind(manager, requester)

    await manager.request_residency(
        requester,
        [_demand("cuda:0", 8), _demand("cpu", 2)],
        OnDemandPriority.NORMAL,
    )

    assert victim.evict_calls == 1
    assert manager.has_reservation("requester")

    # Both device reservations should be recorded.
    requester_reservations = manager._residency_ledger["requester"]
    reserved_devices = { reservation.device for reservation in requester_reservations }

    assert reserved_devices == {"cuda:0", "cpu"}


@pytest.mark.asyncio
async def test_force_evict_all_clears_other_components_on_same_devices():
    manager = ModelResidencyManager()

    a = FakeComponent("a", eviction_grace_period="0s", cooldown_period="0s")
    b = FakeComponent("b", eviction_grace_period="0s", cooldown_period="0s")
    requester = FakeComponent("requester")
    _preload_component(manager, a, memory_bytes=10)
    _preload_component(manager, b, memory_bytes=10)
    # Requester holds a reservation on cpu too, so force_evict_all knows which
    # devices to clear.
    _preload_component(manager, requester, memory_bytes=1)

    await manager.force_evict_all(requester)

    assert a.evict_calls == 1
    assert b.evict_calls == 1
    assert not manager.has_reservation("a")
    assert not manager.has_reservation("b")


@pytest.mark.asyncio
async def test_force_evict_all_skips_requester_itself():
    manager = ModelResidencyManager()

    other = FakeComponent("other", eviction_grace_period="0s", cooldown_period="0s")
    requester = FakeComponent("requester")
    _preload_component(manager, other, memory_bytes=10)
    _preload_component(manager, requester, memory_bytes=5)

    await manager.force_evict_all(requester)

    assert other.evict_calls == 1
    assert requester.evict_calls == 0
    assert manager.has_reservation("requester")


@pytest.mark.asyncio
async def test_notify_component_idle_wakes_waiters():
    manager = ModelResidencyManager()
    manager._query_total_memory = lambda _d: 10
    _preload_component(manager, FakeComponent("blocker", on_demand=False), memory_bytes=10)

    requester = FakeComponent("requester", admission_timeout="5s")
    _bind(manager, requester)

    async def _request() -> bool:
        try:
            await manager.request_residency(
                requester, [_demand("cpu", 5)], OnDemandPriority.NORMAL
            )
            return True
        except InsufficientMemoryError:
            return False

    task = asyncio.create_task(_request())
    await asyncio.sleep(0.1)
    assert not task.done()

    manager.release_residency("blocker")
    manager.notify_component_idle("requester")

    succeeded = await asyncio.wait_for(task, timeout=2)

    assert succeeded
    assert manager.has_reservation("requester")


@pytest.mark.asyncio
async def test_untracked_device_bypasses_capacity_check():
    """Devices without a queryable total memory (cpu/mps default to 0) are
    treated as unbounded — admission must succeed without triggering eviction
    even when another component is already loaded on the same device.
    """
    manager = ModelResidencyManager()
    # Do NOT override _query_total_memory: default behavior is 0 for cpu.

    blocker = FakeComponent("blocker")
    _preload_component(manager, blocker, memory_bytes=10 * 1024 * 1024 * 1024)

    requester = FakeComponent("requester")
    _bind(manager, requester)

    await manager.request_residency(
        requester, [_demand("cpu", 4 * 1024 * 1024 * 1024)], OnDemandPriority.NORMAL
    )

    assert manager.has_reservation("requester")
    assert manager.has_reservation("blocker")
    assert blocker.evict_calls == 0


@pytest.mark.asyncio
async def test_dispose_cancels_pending_requests_and_warns_on_leaked_ledger(monkeypatch):
    from mindor.core.component.services.model import residency as residency_module

    captured: List[str] = []
    monkeypatch.setattr(
        residency_module.logging,
        "warning",
        lambda message, *a, **k: captured.append(message),
    )

    manager = ModelResidencyManager()
    manager._residency_ledger["leaked"] = [ResidencyEntry("leaked", "cpu", 10, "active")]

    await manager.dispose()

    assert any("entries still in ledger" in msg for msg in captured)
