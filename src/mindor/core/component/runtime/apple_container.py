from __future__ import annotations

from typing import Any, Dict, List, Optional
from mindor.dsl.schema.component import ComponentConfig
from mindor.dsl.schema.runtime import AppleContainerRuntimeConfig
from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.runtime.common import (
    ComponentRuntimeProxy,
    ComponentRuntimeWorker,
)
from mindor.core.component.runtime.container import (
    ComponentContainerRuntimeManager,
    ComponentContainerSpec,
)
from mindor.core.foundation.runtime.ipc_apple_container_attach_channel import IpcAppleContainerAttachChannel
from mindor.core.foundation.runtime.ipc_dispatcher import IpcStdioDispatcher
from mindor.core.foundation.runtime.ipc_stdio_channel import IpcStdioChannel, IpcStdioListener
from mindor.core.utils.streams.stdio_pipe import create_stdio_pipe_stream
from mindor.core.component.runtime.base.ipc_stdio_channel import stdio_worker_factory
from mindor.core.foundation.variable.time import parse_time
from mindor.core.runtime.container import ContainerImageKind
from mindor.core.foundation.containers.apple_container import AppleContainerOptions
from mindor.core.runtime.apple_container import (
    AppleContainerRuntime,
    AppleContainerRuntimeBackend,
)
from mindor.core.utils.streams.apple_container_attach import AppleContainerAttachStream
from pathlib import Path
import asyncio

class ComponentAppleContainerRuntimeBackend(AppleContainerRuntimeBackend):
    """Image + container preparer for a component runtime on Apple Container."""

    def __init__(
        self,
        worker_id: str,
        runtime_config: AppleContainerRuntimeConfig,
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

    def _resolve_container_options(self) -> AppleContainerOptions:
        options = super()._resolve_container_options()

        if self.runtime_config.container.command is None and self.runtime_config.container.entrypoint is None:
            options.entrypoint = [ "python", "-m", "mindor.core.component.runtime.apple_container" ]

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
        return [ "python", "-m", "mindor.core.component.runtime.apple_container" ]

    def _container_create_params(self) -> Dict[str, Any]:
        # tty=False so the container's stdout/stderr arrive as separate streams
        # under the CLI's attach. stdin_open=True keeps stdin attached for IPC
        # writes from the parent.
        return { "tty": False, "stdin_open": True }

class ComponentAppleContainerRuntimeWorker(ComponentRuntimeWorker):
    """Component-side worker that runs inside the Apple Container.

    Transport I/O is inherited from ``ComponentRuntimeWorker`` — the
    channel passed in wraps the container's stdin/stdout. The parent
    ``container start -a -i <name>`` subprocess connects its stdio to
    the container's stdio, and the worker's ``main()`` carves fd 0/1
    off into that channel before redirecting them to stderr."""

class ComponentAppleContainerRuntimeProxy(ComponentRuntimeProxy):
    """Apple Container attach-based IPC proxy. The adapter forwards
    send/recv to the async-native underlying channel."""
    channel: IpcAppleContainerAttachChannel

    async def _send_message(self, message: bytes) -> None:
        await self.channel.send(message)

    async def _recv_message(self) -> Optional[bytes]:
        return await self.channel.recv()

class ComponentAppleContainerRuntimeManager(ComponentContainerRuntimeManager):
    """Component-side manager: composes a `ComponentAppleContainerRuntimeBackend`
    with a `ComponentAppleContainerRuntimeProxy` over an
    `AppleContainerAttachStream` (subprocess stdin/stdout).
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

        self._runtime: Optional[AppleContainerRuntime] = None

    def _create_backend(
        self,
        component_id: str,
        runtime_config: AppleContainerRuntimeConfig,
        verbose: bool,
    ) -> ComponentAppleContainerRuntimeBackend:
        return ComponentAppleContainerRuntimeBackend(
            worker_id=component_id,
            runtime_config=runtime_config,
            verbose=verbose,
        )

    def _create_proxy(self, channel: IpcAppleContainerAttachChannel) -> ComponentAppleContainerRuntimeProxy:
        proxy = ComponentAppleContainerRuntimeProxy(
            self.worker_id,
            self.component_config,
            self.global_configs,
            channel,
        )

        proxy._start_timeout = self._start_timeout
        proxy._stop_timeout  = self._stop_timeout

        return proxy

    async def _attach_channel(self) -> IpcAppleContainerAttachChannel:
        """Spawn `container start -a -i <name>` and wrap its stdin/stdout as
        the IPC channel. The subprocess is what actually starts the container
        (no separate `runtime.start()` call needed). The subprocess inherits
        stderr as a pipe so the container's logs are captured off the IPC
        stream."""
        process = await asyncio.create_subprocess_exec(
            "container", "start", "-a", "-i", self._runtime.container_name,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        return IpcAppleContainerAttachChannel(AppleContainerAttachStream(process))

    async def _detach_channel(self, channel: IpcAppleContainerAttachChannel) -> None:
        await channel.close()

def main() -> None:
    """Entrypoint when launched as `python -m mindor.core.component.runtime.apple_container`."""
    listener = IpcStdioListener(IpcStdioChannel(create_stdio_pipe_stream()))
    dispatcher = IpcStdioDispatcher(listener, stdio_worker_factory(ComponentAppleContainerRuntimeWorker))

    try:
        asyncio.run(dispatcher.serve())
    except KeyboardInterrupt:
        # Parent forwards SIGINT to the process group on `model-compose down`
        # / Ctrl+C; the dispatch loop already ran its shutdown in `finally`,
        # so there's nothing left to report.
        pass

if __name__ == "__main__":
    main()
