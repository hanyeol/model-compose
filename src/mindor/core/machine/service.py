from __future__ import annotations

from typing import Dict, List, Tuple, Union
from mindor.dsl.schema.machine import MachineConfig, GenericMachineConfig, RunPodMachineConfig, VastaiMachineConfig
from mindor.core.machine.common import CommonMachine
from mindor.core.machine.generic import GenericMachine
from mindor.core.machine.runpod import RunPodMachine
from mindor.core.machine.vastai import VastaiMachine
from mindor.core.logger import logging
import asyncio

class MachineService:
    """Single authority for machine lifecycle shared across components.

    Every poolable machine type flows through one API:
    ``acquire_machine(config, worker_id, worker_module)`` returns a
    ``CommonMachine`` handle and ``release_machine(machine)`` drops a
    reference. Configs with ``id`` (top-level ``machines:`` declarations,
    pre-resolved from string refs upstream) share one handle keyed by
    that id; inline configs (no id) get their own handle keyed by
    ``worker_id`` with refcount=1. Teardown runs on the last release.

    The ``CommonMachine`` subclass determines how the handle is backed:

    - ``GenericMachine`` (SSH-reachable self-provided host): one SSH
      transport per ``machine.id``, ``open_channel`` opens a fresh exec
      session running the pod worker module. Mindor source + bootstrap
      requirements are uploaded on first ``start`` and cached
      across sessions.
    - ``RunPodMachine`` / ``VastaiMachine`` (cloud-managed pod/instance):
      one provider resource per ``machine.id`` running an in-machine
      dispatcher; ``open_channel`` opens a WebSocket that the dispatcher
      fronts with a spawned subprocess.
    """
    def __init__(self):
        self._machines: Dict[str, CommonMachine] = {}
        self._machine_ref_counts: Dict[str, int] = {}

        self._lock: asyncio.Lock = asyncio.Lock()

    async def acquire_machine(
        self,
        config: MachineConfig,
        worker_id: str,
        worker_module: str,
    ) -> CommonMachine:
        """Return the machine for ``config``, provisioning on first
        use. Configs with ``id`` share across callers; inline configs
        (no id) get their own handle keyed by ``worker_id``.
        ``worker_module`` is the dotted path (``python -m <module>``)
        the caller wants the machine to spawn per channel — a component-
        layer concern passed through so the machine stays agnostic of
        what runs on it. Pair every acquire with a matching
        ``release_machine``."""
        async with self._lock:
            machine_id = config.id if config.id is not None else worker_id
            machine = self._machines.get(machine_id)

            if machine is None:
                machine = self._create_machine(machine_id, config, worker_module)

            if not machine.started:
                # start raises on provisioning failure — propagate so
                # the half-provisioned handle is never cached; the next acquire
                # gets a clean retry.
                await machine.start()

                self._machines[machine_id] = machine
                self._machine_ref_counts[machine_id] = 0

                logging.info("machine: '%s' provisioned", machine_id)

            self._machine_ref_counts[machine_id] += 1

            return machine

    async def release_machine(self, machine: CommonMachine) -> None:
        """Drop one reference to the machine. Tears it down when
        the refcount reaches zero; no-op when the handle is not currently
        held. Caller passes back the handle obtained from
        ``acquire_machine`` so the service does not need to recompute the
        shared key from a config."""
        async with self._lock:
            ref_count = self._machine_ref_counts.get(machine.machine_id, 0) - 1

            if ref_count < 0:
                return

            self._machine_ref_counts[machine.machine_id] = ref_count

            if ref_count == 0:
                self._machines.pop(machine.machine_id, None)
                self._machine_ref_counts.pop(machine.machine_id, None)

                try:
                    await machine.remove()
                except Exception as e:
                    logging.warning("machine: '%s' remove failed: %s", machine.machine_id, e)
                else:
                    logging.info("machine: '%s' removed", machine.machine_id)

    async def terminate(self) -> None:
        """Remove any machine still held, ignoring refcounts.
        Called at controller teardown as a safety net; well-behaved
        components should have released already."""
        async with self._lock:
            for machine_id, machine in list(self._machines.items()):
                try:
                    await machine.remove()
                except Exception as e:
                    logging.warning("machine: '%s' remove failed: %s", machine_id, e)

            self._machines.clear()
            self._machine_ref_counts.clear()

    @staticmethod
    def get_setup_requirements(machine: MachineConfig) -> List[Union[str, Tuple[str, List[str]]]]:
        """Host-side package requirements implied by this machine type.
        Flows into the runtime manager's ``_get_setup_requirements`` so the
        controller installs ``runpod`` / ``vastai`` / ``paramiko`` /
        ``websockets`` before the service tries to use them."""
        if isinstance(machine, GenericMachineConfig):
            return [ "paramiko" ]

        if isinstance(machine, RunPodMachineConfig):
            return [ "websockets", "runpod" ]

        if isinstance(machine, VastaiMachineConfig):
            return [ "websockets", "vastai" ]

        return []

    @staticmethod
    def _create_machine(
        machine_id: str,
        config: MachineConfig,
        worker_module: str,
    ) -> CommonMachine:
        if isinstance(config, GenericMachineConfig):
            return GenericMachine(machine_id, config, worker_module)

        if isinstance(config, RunPodMachineConfig):
            return RunPodMachine(machine_id, config, worker_module)

        if isinstance(config, VastaiMachineConfig):
            return VastaiMachine(machine_id, config, worker_module)

        raise ValueError(f"Unsupported machine config type: {type(config).__name__}")
