from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Awaitable, Callable, Optional
from .ipc_frame import IpcFrame

# Handler the listener invokes for each accepted channel. One task per
# connection; the listener owns task lifecycle.
IpcChannelHandler = Callable[["IpcChannel"], Awaitable[None]]

class IpcChannel(ABC):
    """One bidirectional IPC byte stream between the host and a worker.

    Carries complete IPC frames (``IpcMessage`` wire format: header_len +
    binary_len prefix + payload) as whole units — one ``send`` / one
    ``recv`` per frame. Concrete implementations wrap different
    transports: WebSocket for cloud (proxy constraint), raw byte stream
    over SSH tunnel for self-provided hosts, etc. The channel never
    parses the JSON header; it only knows frame boundaries.
    """

    @abstractmethod
    async def send(self, data: bytes) -> None:
        """Push one complete IPC frame to the far side. Blocks until the
        transport has accepted the bytes."""

    @abstractmethod
    async def recv(self) -> Optional[bytes]:
        """Pull one complete IPC frame from the far side. Returns ``None``
        on normal EOF (peer closed the stream)."""

    @abstractmethod
    async def close(self) -> None:
        """Release the transport. Idempotent. Any in-flight ``recv`` on
        another task observes EOF."""

class IpcStreamChannel(IpcChannel):
    """``IpcChannel`` over a bytestream transport.

    Subclasses expose byte-level reads via ``_read_exactly(length)`` and
    the base reassembles a frame from the fixed-size prefix plus the body
    it declares. Pairs with any bytestream utility in ``utils/channels/``
    (stdio pipes, docker attach socket, SSH exec channel, etc.) — the
    adapter only has to translate the util's blocking I/O into an awaitable
    ``_read_exactly``. Datagram transports whose read primitive already
    returns one message (WebSocket, ``multiprocessing.Queue``) subclass
    ``IpcChannel`` directly and skip this base.
    """

    async def recv(self) -> Optional[bytes]:
        prefix = await self._read_exactly(IpcFrame.prefix_size())

        if prefix is None:
            return None

        body = await self._read_exactly(IpcFrame.body_length(prefix))

        if body is None:
            return None

        return prefix + body

    @abstractmethod
    async def _read_exactly(self, length: int) -> Optional[bytes]:
        """Pull exactly ``length`` bytes from the underlying stream. Return
        ``None`` on EOF before the full amount is available."""

class IpcChannelListener(ABC):
    """Accepts N authorized connections and runs ``handler`` per channel.

    ``IpcDispatcher`` wraps this listener with its own per-channel
    handler (spawn subprocess + pump frames). Transport specifics (WS
    upgrade, SSH tunnel accept) live in listener subclasses; the
    dispatcher class does not change when a new transport is added.
    """

    @abstractmethod
    async def serve(self, handler: IpcChannelHandler) -> None:
        """Bind, accept connections until closed, and run ``handler`` for
        each authorized channel concurrently. Blocks the calling
        coroutine; typical use is as a pod entrypoint's
        ``asyncio.run(listener.serve(handler))``."""
