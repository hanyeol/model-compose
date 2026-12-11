from __future__ import annotations

from typing import Any, BinaryIO, Callable, Optional
from mindor.core.foundation.runtime.ipc_channel import IpcChannelHandler, IpcChannelListener, IpcStreamChannel
from mindor.core.foundation.runtime.ipc_frame import IpcFrame
from mindor.core.foundation.runtime.ipc_message import IpcMessage
from mindor.core.utils.streams.stdio_pipe import StdioPipeStream
import asyncio

# Factory that builds the worker after the START handshake on a stdio
# channel. Receives the START message and the channel wrapping the
# worker's stdin/stdout IPC pair; returns anything with an async ``run()``.
IpcStdioWorkerFactory = Callable[[IpcMessage, "IpcStdioChannel"], Any]

class IpcStdioChannel(IpcStreamChannel):
    """``IpcStreamChannel`` adapter over a blocking ``StdioPipeStream``.

    The sync bytestream lives in ``utils/channels/stdio_stream.py``;
    this adapter bounces each read through the default executor so the
    event loop stays responsive while frame assembly is handled by the
    ``IpcStreamChannel`` base.
    """
    def __init__(self, stream: StdioPipeStream) -> None:
        self._stream: StdioPipeStream = stream

    @property
    def ipc_in(self) -> BinaryIO:
        """Raw inbound handle. Exposed so the machine-worker's venv re-exec
        path can ``dup2`` the IPC fds back onto 0/1 before ``os.execve``."""
        return self._stream.pipe_in

    @property
    def ipc_out(self) -> BinaryIO:
        return self._stream.pipe_out

    async def send(self, data: bytes) -> None:
        await asyncio.get_event_loop().run_in_executor(None, self._stream.send, data)

    def recv_sync(self) -> Optional[bytes]:
        """Blocking frame read; used BEFORE the asyncio loop starts for
        callers that need to inspect a frame before committing to the
        worker lifecycle (e.g. the machine-worker's venv re-exec gate)."""
        prefix = self._stream.read(IpcFrame.prefix_size())

        if prefix is None:
            return None

        body = self._stream.read(IpcFrame.body_length(prefix))

        if body is None:
            return None

        return prefix + body

    async def close(self) -> None:
        await asyncio.get_event_loop().run_in_executor(None, self._stream.close)

    async def _read_exactly(self, length: int) -> Optional[bytes]:
        return await asyncio.get_event_loop().run_in_executor(None, self._stream.read, length)

class IpcStdioListener(IpcChannelListener):
    """One-shot listener that emits a pre-created stdio channel exactly
    once. Worker-side counterpart to ``IpcWebSocketListener``'s
    N-connection model — the worker's stdin/stdout is its only IPC
    endpoint, so "accepting" means producing that single channel.

    Pair with ``IpcStdioDispatcher`` for symmetry with the cloud-side
    ``IpcWebSocketListener`` + ``IpcDispatcher`` composition.
    """
    def __init__(self, channel: IpcStdioChannel) -> None:
        self._channel: IpcStdioChannel = channel

    async def serve(self, handler: IpcChannelHandler) -> None:
        await handler(self._channel)
