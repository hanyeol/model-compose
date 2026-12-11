from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple, Union
from mindor.dsl.schema.component import ComponentConfig
from mindor.dsl.schema.runtime import DockerRuntimeConfig
from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.runtime.common import (
    ComponentRuntimeProxy,
    ComponentRuntimeWorker,
)
from mindor.core.component.runtime.container import (
    ComponentContainerRuntimeManager,
    ComponentContainerSpec,
)
from mindor.core.foundation.runtime.ipc_dispatcher import IpcStdioDispatcher
from mindor.core.foundation.runtime.ipc_docker_attach_channel import IpcDockerAttachChannel
from mindor.core.foundation.runtime.ipc_stdio_channel import IpcStdioChannel, IpcStdioListener
from mindor.core.utils.streams.stdio_pipe import create_stdio_pipe_stream
from mindor.core.component.runtime.base.ipc_stdio_channel import stdio_worker_factory
from mindor.core.foundation.variable.time import parse_time
from mindor.core.runtime.container import ContainerImageKind
from mindor.core.foundation.containers.docker import DockerContainerOptions
from mindor.core.runtime.docker import DockerRuntime, DockerRuntimeBackend
from mindor.core.utils.streams.docker_attach import DockerAttachStream
from pathlib import Path
import asyncio

class ComponentDockerRuntimeBackend(DockerRuntimeBackend):
    """Image + container preparer for a component runtime."""
    def __init__(
        self,
        worker_id: str,
        runtime_config: DockerRuntimeConfig,
        verbose: bool = False,
    ):
        super().__init__(runtime_config=runtime_config, verbose=verbose)

        self.worker_id: str = worker_id

    def _default_image_tag(self) -> str:
        if self._image_kind == ContainerImageKind.CUSTOM:
            return self._custom_image_tag()

        if self._image_kind == ContainerImageKind.DERIVED:
            return self._derived_image_tag()

        return self._standard_image_tag()

    def _default_container_name(self) -> str:
        return ComponentContainerSpec.default_container_name(self.worker_id)

    def _resolve_container_options(self) -> DockerContainerOptions:
        options = super()._resolve_container_options()

        if self.runtime_config.container.command is None and self.runtime_config.container.entrypoint is None:
            options.entrypoint = [ "python", "-m", "mindor.core.component.runtime.docker" ]

        return options

    def _image_assets_dir(self) -> Path:
        return ComponentContainerSpec.image_assets_dir()

    def _standard_image_tag(self) -> str:
        return ComponentContainerSpec.standard_image_tag()

    def _derived_image_tag(self) -> str:
        return ComponentContainerSpec.derived_image_tag(self.worker_id)

    def _custom_image_tag(self) -> str:
        return ComponentContainerSpec.custom_image_tag(self.worker_id)

    def _standard_image_command(self) -> List[str]:
        return [ "python", "-m", "mindor.core.component.runtime.docker" ]

    def _container_create_params(self) -> Dict[str, Any]:
        # tty=False so the daemon emits stdout/stderr as separate multiplex
        # frames. stdin_open=True keeps the container's stdin attached for
        # IPC writes from the manager.
        return { "tty": False, "stdin_open": True }

class ComponentDockerRuntimeWorker(ComponentRuntimeWorker):
    """Component-side worker that runs inside the docker container.

    Transport I/O is inherited from ``ComponentRuntimeWorker`` — the
    channel passed in is the ``IpcStdioChannel`` carved off from the
    attach-connected stdin/stdout before fd 0/1 were redirected to
    stderr."""

class ComponentDockerRuntimeProxy(ComponentRuntimeProxy):
    """Docker attach-based IPC proxy. The ``IpcDockerAttachChannel``
    adapter owns the sync→async dispatch, so send/recv delegate directly."""
    channel: IpcDockerAttachChannel

    async def _send_message(self, message: bytes) -> None:
        await self.channel.send(message)

    async def _recv_message(self) -> Optional[bytes]:
        return await self.channel.recv()

class ComponentDockerRuntimeManager(ComponentContainerRuntimeManager):
    """Component-side manager: composes a `ComponentDockerRuntimeBackend`
    (image + container lifecycle) with a `ComponentDockerRuntimeProxy` over a
    `DockerAttachStream` to the container's stdin/stdout.

    No bind-mount, no host socket, no uid mapping — IPC travels over the
    docker daemon's attach stream, which works uniformly on Linux native
    daemons and macOS Docker Desktop.
    """
    def __init__(
        self,
        component_id: str,
        component_config: ComponentConfig,
        global_configs: ComponentGlobalConfigs,
        verbose: bool = False,
    ):
        super().__init__(component_id, component_config, global_configs, verbose=verbose)

        self._start_timeout = parse_time(component_config.runtime.start_timeout) if component_config.runtime.start_timeout is not None else None
        self._stop_timeout  = parse_time(component_config.runtime.stop_timeout) if component_config.runtime.stop_timeout is not None else None

        self._runtime: Optional[DockerRuntime] = None

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "docker" ]

    def _create_backend(
        self,
        component_id: str,
        runtime_config: DockerRuntimeConfig,
        verbose: bool,
    ) -> ComponentDockerRuntimeBackend:
        return ComponentDockerRuntimeBackend(
            worker_id=component_id,
            runtime_config=runtime_config,
            verbose=verbose,
        )

    def _create_proxy(self, channel: IpcDockerAttachChannel) -> ComponentDockerRuntimeProxy:
        proxy = ComponentDockerRuntimeProxy(
            self.worker_id,
            self.component_config,
            self.global_configs,
            channel,
        )

        proxy._start_timeout = self._start_timeout
        proxy._stop_timeout  = self._stop_timeout

        return proxy

    async def _attach_channel(self) -> IpcDockerAttachChannel:
        loop = asyncio.get_event_loop()

        attach = await loop.run_in_executor(None, self._open_attach_channel)
        # Close the attach socket when the container exits so the proxy's
        # `recv` observes EOF — docker's attach stream otherwise can block
        # indefinitely after `docker kill`.
        await self._runtime.start(detach=True, on_exit=attach.close)

        return IpcDockerAttachChannel(attach)

    async def _detach_channel(self, channel: IpcDockerAttachChannel) -> None:
        await channel.close()

    def _open_attach_channel(self) -> DockerAttachStream:
        """Open a bidirectional attach channel to the container's
        stdin/stdout/stderr stream via the daemon's attach socket."""
        container = self._runtime.get_container()
        sock = container.attach_socket(params={
            "stdin": 1,
            "stdout": 1,
            "stderr": 1,
            "stream": 1,
        })

        return DockerAttachStream(sock)

def main() -> None:
    """Entrypoint when launched as `python -m mindor.core.component.runtime.docker`."""
    listener = IpcStdioListener(IpcStdioChannel(create_stdio_pipe_stream()))
    dispatcher = IpcStdioDispatcher(listener, stdio_worker_factory(ComponentDockerRuntimeWorker))

    try:
        asyncio.run(dispatcher.serve())
    except KeyboardInterrupt:
        # Parent forwards SIGINT to the process group on `model-compose down`
        # / Ctrl+C; the dispatch loop already ran its shutdown in `finally`,
        # so there's nothing left to report.
        pass

if __name__ == "__main__":
    main()
