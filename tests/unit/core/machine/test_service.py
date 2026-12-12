"""MachineService acquire/release refcount semantics.

Machine handles are mocked to avoid real SSH / cloud API calls; we only
verify the service's lifecycle contract."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from mindor.dsl.schema.machine import (
    GenericMachineConfig,
    RunPodMachineConfig,
    VastaiMachineConfig,
    MachineType,
)
from mindor.core.machine.service import MachineService


def _generic_machine(mid: str = "lab", host: str = "example.com") -> GenericMachineConfig:
    return GenericMachineConfig(
        id=mid,
        type=MachineType.GENERIC,
        host=host,
        user="root",
        key="/tmp/fake-key",
    )


def _runpod_machine(mid: str = "gpu1") -> RunPodMachineConfig:
    return RunPodMachineConfig(
        id=mid,
        type=MachineType.RUNPOD,
        api_key="fake-key",
        gpu_type="NVIDIA RTX A6000",
    )


def _vastai_machine(mid: str = "vast") -> VastaiMachineConfig:
    return VastaiMachineConfig(
        id=mid,
        type=MachineType.VASTAI,
        api_key="fake-key",
        gpu_type="RTX_4090",
    )


def _mock_shared(machine_id: str):
    """Build a ``CommonMachine`` mock whose ``machine_id`` matches what the
    service would assign — service passes the shared key to the constructor
    and then reads it back on release. ``started`` flips to True after
    ``start`` is awaited so a second acquire takes the cached path."""
    m = MagicMock()
    m.machine_id = machine_id
    m.started = False

    async def _flip_started():
        m.started = True

    m.start = AsyncMock(side_effect=_flip_started)
    m.remove = AsyncMock()
    return m


@pytest.mark.asyncio
async def test_first_acquire_provisions_generic_machine():
    machine = _generic_machine()
    service = MachineService()

    with patch("mindor.core.machine.service.GenericMachine") as machine_cls:
        shared = _mock_shared("lab")
        machine_cls.return_value = shared

        result = await service.acquire_machine(machine, worker_id="compA", worker_module="test.worker")

        assert result is shared
        shared.start.assert_awaited_once()


@pytest.mark.asyncio
async def test_first_acquire_provisions_runpod_machine():
    machine = _runpod_machine()
    service = MachineService()

    with patch("mindor.core.machine.service.RunPodMachine") as machine_cls:
        shared = _mock_shared("gpu1")
        machine_cls.return_value = shared

        result = await service.acquire_machine(machine, worker_id="compA", worker_module="test.worker")

        assert result is shared
        shared.start.assert_awaited_once()


@pytest.mark.asyncio
async def test_first_acquire_provisions_vastai_machine():
    machine = _vastai_machine()
    service = MachineService()

    with patch("mindor.core.machine.service.VastaiMachine") as machine_cls:
        shared = _mock_shared("vast")
        machine_cls.return_value = shared

        result = await service.acquire_machine(machine, worker_id="compA", worker_module="test.worker")

        assert result is shared
        shared.start.assert_awaited_once()


@pytest.mark.asyncio
async def test_second_acquire_reuses_shared_machine_without_reprovision():
    machine = _runpod_machine()
    service = MachineService()

    with patch("mindor.core.machine.service.RunPodMachine") as machine_cls:
        shared = _mock_shared("gpu1")
        machine_cls.return_value = shared

        first = await service.acquire_machine(machine, worker_id="compA", worker_module="test.worker")
        second = await service.acquire_machine(machine, worker_id="compB", worker_module="test.worker")

        assert first is second
        # Second component reuses the registered pool entry; constructor
        # runs exactly once.
        assert machine_cls.call_count == 1


@pytest.mark.asyncio
async def test_release_machine_removes_only_at_zero_refcount():
    machine = _runpod_machine()
    service = MachineService()

    with patch("mindor.core.machine.service.RunPodMachine") as machine_cls:
        shared = _mock_shared("gpu1")
        machine_cls.return_value = shared

        await service.acquire_machine(machine, worker_id="compA", worker_module="test.worker")
        await service.acquire_machine(machine, worker_id="compB", worker_module="test.worker")

        await service.release_machine(shared)
        shared.remove.assert_not_awaited()

        await service.release_machine(shared)
        shared.remove.assert_awaited_once()


@pytest.mark.asyncio
async def test_acquire_machine_after_full_release_builds_new():
    machine = _runpod_machine()
    service = MachineService()

    with patch("mindor.core.machine.service.RunPodMachine") as machine_cls:
        instances = [_mock_shared("gpu1"), _mock_shared("gpu1")]
        machine_cls.side_effect = instances

        first = await service.acquire_machine(machine, worker_id="compA", worker_module="test.worker")
        await service.release_machine(first)

        second = await service.acquire_machine(machine, worker_id="compA", worker_module="test.worker")

        assert first is not second
        assert machine_cls.call_count == 2


@pytest.mark.asyncio
async def test_inline_machine_keyed_by_worker_id():
    """Machines without an ``id`` bypass the registered pool and key by the
    caller's worker_id — each component gets its own ephemeral entry."""
    service = MachineService()

    config = RunPodMachineConfig(
        type=MachineType.RUNPOD,
        api_key="fake", gpu_type="NVIDIA RTX A6000",
    )

    with patch("mindor.core.machine.service.RunPodMachine") as machine_cls:
        a = _mock_shared("compA")
        b = _mock_shared("compB")
        machine_cls.side_effect = [a, b]

        first = await service.acquire_machine(config, worker_id="compA", worker_module="test.worker")
        second = await service.acquire_machine(config, worker_id="compB", worker_module="test.worker")

        # Different worker_ids → distinct inline handles even though the
        # machine configs are identical.
        assert first is not second
        assert machine_cls.call_count == 2


@pytest.mark.asyncio
async def test_terminate_removes_all_machines():
    a_config = _runpod_machine("a")
    b_config = _vastai_machine("b")
    service = MachineService()

    with patch("mindor.core.machine.service.RunPodMachine") as runpod_cls, \
         patch("mindor.core.machine.service.VastaiMachine") as vastai_cls:
        sa = _mock_shared("a")
        sb = _mock_shared("b")
        runpod_cls.return_value = sa
        vastai_cls.return_value = sb

        await service.acquire_machine(a_config, worker_id="compA", worker_module="test.worker")
        await service.acquire_machine(b_config, worker_id="compB", worker_module="test.worker")

        await service.terminate()

        sa.remove.assert_awaited_once()
        sb.remove.assert_awaited_once()


def test_get_setup_requirements_by_type():
    """Host-side package requirements mapped per machine type."""
    assert MachineService.get_setup_requirements(_generic_machine()) == ["paramiko"]

    runpod_reqs = MachineService.get_setup_requirements(_runpod_machine())
    assert "runpod" in runpod_reqs and "websockets" in runpod_reqs

    vastai_reqs = MachineService.get_setup_requirements(_vastai_machine())
    assert "vastai" in vastai_reqs and "websockets" in vastai_reqs
