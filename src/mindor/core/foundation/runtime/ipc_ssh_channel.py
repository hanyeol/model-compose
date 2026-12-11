from __future__ import annotations

from typing import Optional
from mindor.core.foundation.runtime.ipc_channel import IpcStreamChannel
from mindor.core.utils.streams.ssh_channel import SshChannelStream

class IpcSshChannel(IpcStreamChannel):
    """``IpcStreamChannel`` adapter over an async-native ``SshChannelStream``.

    ``SshChannelStream`` already dispatches paramiko's blocking I/O to
    threads internally; this adapter forwards send/read directly. Frame
    assembly is handled by the ``IpcStreamChannel`` base.
    """
    def __init__(self, stream: SshChannelStream) -> None:
        self._stream: SshChannelStream = stream

    async def send(self, data: bytes) -> None:
        await self._stream.send(data)

    async def close(self) -> None:
        self._stream.close()

    async def _read_exactly(self, length: int) -> Optional[bytes]:
        return await self._stream.read(length)
