from __future__ import annotations

from typing import Optional
from mindor.core.foundation.runtime.ipc_channel import IpcStreamChannel
from mindor.core.utils.streams.subprocess_pipe import SubprocessPipeStream
import asyncio

class IpcPipeChannel(IpcStreamChannel):
    """``IpcStreamChannel`` adapter over a blocking ``SubprocessPipeStream``.

    Used by workers whose IPC runs on inherited pipe fds (venv local,
    container workers that own raw fd pairs). Each read bounces the
    underlying blocking call through the default executor so the event
    loop stays responsive; ``close`` releases the sync channel's fds
    the same way.
    """
    def __init__(self, stream: SubprocessPipeStream) -> None:
        self._stream: SubprocessPipeStream = stream

    async def send(self, data: bytes) -> None:
        await asyncio.get_event_loop().run_in_executor(None, self._stream.send, data)

    async def close(self) -> None:
        await asyncio.get_event_loop().run_in_executor(None, self._stream.close)

    async def _read_exactly(self, length: int) -> Optional[bytes]:
        return await asyncio.get_event_loop().run_in_executor(None, self._stream.read, length)
