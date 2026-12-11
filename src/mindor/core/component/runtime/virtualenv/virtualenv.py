from __future__ import annotations

from typing import List, Optional, Tuple, Union
from mindor.dsl.schema.component import ComponentConfig
from mindor.dsl.schema.machine import MachineConfig
from mindor.dsl.schema.runtime import VirtualEnvRuntimeConfig
from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.runtime.common import ComponentRuntimeManager, ComponentRuntimeProxy
from mindor.core.component.runtime.machine import ComponentMachineProxy
from mindor.core.foundation.runtime.ipc_channel import IpcChannel
from mindor.core.foundation.runtime.ipc_pipe_channel import IpcPipeChannel
from mindor.core.foundation.variable.time import parse_time
from mindor.core.machine.service import MachineService
from mindor.core.machine.common import CommonMachine
from mindor.core.runtime.virtualenv import LocalVirtualEnvRuntime
from mindor.core.utils.streams.subprocess_pipe import SubprocessPipeStream
from .local import ComponentLocalVirtualEnvRuntimeProxy
from .label import resolve_venv_label
import os

class ComponentVirtualEnvRuntimeManager(ComponentRuntimeManager):
    """Manager for the virtualenv runtime (isolation axis).

    Two dispatch branches:

    - **No remote**: local venv subprocess via ``LocalVirtualEnvRuntime``
      (bootstrap builds the venv + installs mindor + user requirements
      at ``setup()``).
    - **Remote** (generic SSH / RunPod / Vast.ai): acquire the shared
      machine from ``MachineService``, ``machine.open_channel`` runs the
      pod worker module on the remote, and the worker provisions a
      per-component venv inside the remote under ``{workspace}/.venvs/``
      before re-exec'ing into it. No host-side venv bootstrap."""
    def __init__(
        self,
        component_id: str,
        component_config: ComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService] = None,
    ):
        super().__init__(component_id, component_config, global_configs)

        self._runtime_config: VirtualEnvRuntimeConfig = component_config.runtime
        self._remote_config: Optional[Union[str, MachineConfig]] = component_config.runtime.remote
        self._start_timeout = parse_time(self._runtime_config.start_timeout) if self._runtime_config.start_timeout is not None else None
        self._stop_timeout  = parse_time(self._runtime_config.stop_timeout) if self._runtime_config.stop_timeout is not None else None
        self._venv_label    = resolve_venv_label(component_config)

        self._machine_service: Optional[MachineService] = machine_service
        self._runtime: Optional[LocalVirtualEnvRuntime] = None
        self._shared_machine: Optional[CommonMachine] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        if self._remote_config is not None:
            return MachineService.get_setup_requirements(self._remote_config)

        return None

    async def _setup(self) -> None:
        if self._remote_config is not None and self._machine_service is not None:
            self._shared_machine = await self._machine_service.acquire_machine(
                self._remote_config,
                self.worker_id,
                worker_module=ComponentMachineProxy.worker_module(),
            )

            return

        # Local path: the venv + mindor + user requirements are the slow,
        # cacheable half of this runtime. Materialize them at setup() so a
        # later start() only has to spawn the worker.
        await self._setup_local()

    async def _teardown(self) -> None:
        if self._shared_machine is not None:
            await self._machine_service.release_machine(self._shared_machine)
            self._shared_machine = None

            return

        self._runtime = None

    async def _launch(self) -> IpcChannel:
        if self._shared_machine is not None:
            return await self._shared_machine.open_channel(self.worker_id)

        return await self._launch_local()

    async def _shutdown(self, channel: IpcChannel) -> None:
        if self._shared_machine is not None:
            # Machine lifecycle is the service's responsibility; closing
            # this component's channel is enough. Other components may
            # still be attached to the same machine.
            try:
                await channel.close()
            except Exception:
                pass

            return

        if self._runtime is not None:
            # Don't clear self._runtime — _setup_local creates it once and
            # _launch_local re-starts the same instance on restart. Drop
            # happens in _teardown when the venv itself is released.
            await self._runtime.stop()

    def _create_proxy(self, channel: IpcChannel) -> ComponentRuntimeProxy:
        if self._shared_machine is not None:
            return self._create_machine_proxy(channel)

        proxy = ComponentLocalVirtualEnvRuntimeProxy(
            self.worker_id,
            self.component_config,
            self.global_configs,
            channel,
        )

        proxy._start_timeout = self._start_timeout
        proxy._stop_timeout  = self._stop_timeout

        return proxy

    def _create_machine_proxy(self, channel: IpcChannel) -> ComponentMachineProxy:
        proxy = ComponentMachineProxy(
            self.worker_id,
            self.component_config,
            self.global_configs,
            channel,
        )

        proxy._start_timeout = self._start_timeout
        proxy._stop_timeout  = self._stop_timeout

        return proxy

    async def _setup_local(self) -> None:
        self._runtime = LocalVirtualEnvRuntime(
            worker_id=self.worker_id,
            worker_module=self._local_worker_module(),
            config=self._runtime_config,
            venv_label=self._venv_label,
        )

        async with self._runtime.bootstrap_lock():
            await self._runtime.create_venv()
            await self._runtime.install_mindor_source()
            await self._runtime.install_requirements()

    async def _launch_local(self) -> IpcPipeChannel:
        # Create the pipe pair before spawning so we can hand the child its fds.
        # The Runtime hides whether inheritance happens via POSIX pass_fds or
        # Windows STARTUPINFO.handle_list — we just pass the two fds.
        request_r,  request_w  = os.pipe()
        response_r, response_w = os.pipe()

        try:
            await self._runtime.start(request_fd=request_r, response_fd=response_w)
        finally:
            # The child duplicates its fds; the parent should hold only its own ends.
            os.close(request_r)
            os.close(response_w)

        # Parent uses: read responses on response_r, write requests on request_w.
        return IpcPipeChannel(SubprocessPipeStream(request_fd=response_r, response_fd=request_w))

    def _local_worker_module(self) -> str:
        return "mindor.core.component.runtime.virtualenv.local"
