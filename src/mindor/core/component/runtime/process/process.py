from __future__ import annotations

from typing import Any, List, Optional, Tuple, Union
from mindor.dsl.schema.component import ComponentConfig
from mindor.dsl.schema.runtime import ProcessRuntimeConfig
from mindor.dsl.schema.machine import MachineConfig, RunPodMachineConfig, VastaiMachineConfig
from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.runtime.common import ComponentRuntimeManager, ComponentRuntimeProxy
from mindor.core.component.runtime.machine import CommonMachineBackend
from mindor.core.foundation.variable.time import parse_time
from mindor.core.runtime.process import LocalProcessRuntime, RemoteProcessRuntime
from .local import ComponentLocalProcessRuntimeProxy, Queue, run_local_worker
from .remote import ComponentRemoteProcessRuntimeProxy

_REMOTE_WORKER_MODULE = "mindor.core.component.runtime.process.remote"

class ComponentProcessRuntimeManager(ComponentRuntimeManager):
    """Manager for the process runtime (isolation axis).

    Dispatches between local / SSH paths on its own and delegates to the
    inherited ``_machine_backend`` when the configured machine is cloud-
    managed (RunPod / Vastai)."""
    def __init__(
        self,
        component_id: str,
        component_config: ComponentConfig,
        global_configs: ComponentGlobalConfigs,
    ):
        super().__init__(component_id, component_config, global_configs)

        self._runtime_config: ProcessRuntimeConfig = component_config.runtime
        self._start_timeout = parse_time(self._runtime_config.start_timeout) if self._runtime_config.start_timeout is not None else None
        self._stop_timeout  = parse_time(self._runtime_config.stop_timeout) if self._runtime_config.stop_timeout is not None else None

        self._runtime: Optional[Union[LocalProcessRuntime, RemoteProcessRuntime]] = None
        self._machine_backend: Optional[CommonMachineBackend] = None

        if self._runtime_config.remote is not None:
            self._machine_backend = self._create_machine_backend(self._runtime_config.remote.machine)

    def _create_machine_backend(self, machine: MachineConfig) -> Optional[CommonMachineBackend]:
        if isinstance(machine, RunPodMachineConfig):
            from ..machine.runpod import RunPodMachineBackend
            return RunPodMachineBackend(self.worker_id, self.component_config, self.global_configs, machine)

        if isinstance(machine, VastaiMachineConfig):
            from ..machine.vastai import VastaiMachineBackend
            return VastaiMachineBackend(self.worker_id, self.component_config, self.global_configs, machine)

        return None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        if self._machine_backend is not None:
            return self._machine_backend._get_setup_requirements()

        if self._runtime_config.remote is not None:
            return [ "paramiko" ]

        return None

    async def _setup(self) -> None:
        if self._machine_backend is not None:
            await self._machine_backend.setup()

    async def _teardown(self) -> None:
        if self._machine_backend is not None:
            await self._machine_backend.teardown()

    async def _launch(self) -> Any:
        if self._machine_backend is not None:
            return await self._machine_backend.launch()

        if self._runtime_config.remote is not None:
            return await self._launch_remote()

        return await self._launch_local()

    async def _shutdown(self, channel: Any) -> None:
        if self._machine_backend is not None:
            await self._machine_backend.shutdown(channel)
            return

        if self._runtime is not None:
            await self._runtime.stop()
            self._runtime = None

    def _create_proxy(self, channel: Any) -> ComponentRuntimeProxy:
        if self._machine_backend is not None:
            return self._machine_backend.create_proxy(channel)

        if self._runtime_config.remote is not None:
            proxy: ComponentRuntimeProxy = ComponentRemoteProcessRuntimeProxy(
                self.worker_id,
                self.component_config,
                self.global_configs,
                channel,
            )
        else:
            proxy = ComponentLocalProcessRuntimeProxy(
                self.worker_id,
                self.component_config,
                self.global_configs,
                channel,
            )

        proxy._start_timeout = self._start_timeout
        proxy._stop_timeout  = self._stop_timeout

        return proxy

    async def _launch_local(self) -> Tuple[Queue, Queue]:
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

        return (request_queue, response_queue)

    async def _launch_remote(self) -> Any:
        self._runtime = RemoteProcessRuntime(
            worker_module=_REMOTE_WORKER_MODULE,
            config=self._runtime_config,
        )

        return await self._runtime.start()
