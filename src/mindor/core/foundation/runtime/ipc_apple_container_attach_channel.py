from __future__ import annotations

from typing import Optional
from mindor.core.foundation.runtime.ipc_channel import IpcStreamChannel
from mindor.core.utils.streams.apple_container_attach import AppleContainerAttachStream

class IpcAppleContainerAttachChannel(IpcStreamChannel):
    """``IpcStreamChannel`` adapter over an async-native ``AppleContainerAttachStream``.

    Thin wrapper — the underlying channel's I/O is already async-native
    (``asyncio.subprocess.Process`` pipes), so send/read forward directly.
    Frame assembly is handled by the ``IpcStreamChannel`` base.
    """
    def __init__(self, stream: AppleContainerAttachStream) -> None:
        self._stream: AppleContainerAttachStream = stream

    async def send(self, data: bytes) -> None:
        await self._stream.send(data)

    async def close(self) -> None:
        self._stream.close()

    async def _read_exactly(self, length: int) -> Optional[bytes]:
        return await self._stream.read(length)
