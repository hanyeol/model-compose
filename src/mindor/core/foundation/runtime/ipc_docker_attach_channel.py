from __future__ import annotations

from typing import Optional
from mindor.core.foundation.runtime.ipc_channel import IpcStreamChannel
from mindor.core.utils.streams.docker_attach import DockerAttachStream
import asyncio

class IpcDockerAttachChannel(IpcStreamChannel):
    """``IpcStreamChannel`` adapter over a blocking ``DockerAttachStream``.

    Bounces each read through the default executor so the event loop stays
    responsive while docker's attach socket performs blocking I/O. Frame
    assembly is handled by the ``IpcStreamChannel`` base; this adapter
    only deals with sync→async dispatch.
    """
    def __init__(self, stream: DockerAttachStream) -> None:
        self._stream: DockerAttachStream = stream

    async def send(self, data: bytes) -> None:
        await asyncio.get_event_loop().run_in_executor(None, self._stream.send, data)

    async def close(self) -> None:
        await asyncio.get_event_loop().run_in_executor(None, self._stream.close)

    async def _read_exactly(self, length: int) -> Optional[bytes]:
        return await asyncio.get_event_loop().run_in_executor(None, self._stream.read, length)
