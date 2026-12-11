from __future__ import annotations

from typing import List, Optional, Tuple, Union
from mindor.dsl.schema.component import ComponentConfig
from mindor.dsl.schema.machine import MachineConfig
from mindor.dsl.schema.runtime import ProcessRuntimeConfig
from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.runtime.common import ComponentRuntimeManager, ComponentRuntimeProxy
from mindor.core.component.runtime.machine import ComponentMachineProxy
from mindor.core.foundation.runtime.ipc_channel import IpcChannel
from mindor.core.foundation.runtime.ipc_queue_channel import IpcQueueChannel
from mindor.core.foundation.variable.time import parse_time
from mindor.core.machine.service import MachineService
from mindor.core.machine.common import CommonMachine
from mindor.core.runtime.process import LocalProcessRuntime
from .local import ComponentLocalProcessRuntimeProxy, Queue, run_local_worker

class ComponentProcessRuntimeManager(ComponentRuntimeManager):
    """Manager for the process runtime (isolation axis).

    Two dispatch branches:

    - **No remote**: local subprocess via ``LocalProcessRuntime``.
    - **Remote** (generic SSH / RunPod / Vast.ai): acquire the shared
      machine from ``MachineService``, then ``machine.open_channel`` opens
      a fresh IPC channel to a subprocess spawned on the remote (SSH exec
      session for generic, dispatcher-spawned subprocess for cloud).
      Wrapped in ``ComponentMachineProxy``."""
    def __init__(
        self,
        component_id: str,
        component_config: ComponentConfig,
        global_configs: ComponentGlobalConfigs,
        machine_service: Optional[MachineService] = None,
    ):
        super().__init__(component_id, component_config, global_configs)

        self._runtime_config: ProcessRuntimeConfig = component_config.runtime
        self._remote_config: Optional[Union[str, MachineConfig]] = component_config.runtime.remote
        self._start_timeout = parse_time(self._runtime_config.start_timeout) if self._runtime_config.start_timeout is not None else None
        self._stop_timeout  = parse_time(self._runtime_config.stop_timeout) if self._runtime_config.stop_timeout is not None else None

        self._machine_service: Optional[MachineService] = machine_service
        self._runtime: Optional[LocalProcessRuntime] = None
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
            await self._runtime.stop()
            self._runtime = None

    def _create_proxy(self, channel: IpcChannel) -> ComponentRuntimeProxy:
        if self._shared_machine is not None:
            return self._create_machine_proxy(channel)

        proxy = ComponentLocalProcessRuntimeProxy(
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

    async def _launch_local(self) -> IpcQueueChannel:
        request_queue  = Queue()
        response_queue = Queue()

        self._runtime = LocalProcessRuntime(
            entrypoint=run_local_worker,
            args=(
                self.worker_id,
                self.component_config,
                self.global_configs,
                request_queue,
                response_queue,
            ),
            config=self._runtime_config,
        )

        # `mp.Queue` keeps a writer fd on the parent side, so the proxy's
        # blocking `recv` never observes EOF on its own. Have the runtime
        # push a sentinel when the subprocess exits so the supervisor wakes.
        await self._runtime.start(on_exit=lambda: response_queue.put(None))

        # Parent side: reads responses from response_queue, writes requests
        # to request_queue. Worker side flips the two (see `run_local_worker`).
        return IpcQueueChannel(in_queue=response_queue, out_queue=request_queue)
