from __future__ import annotations

from typing import Any, Optional
from mindor.core.logger import logging
from .ipc_channel import IpcChannel, IpcChannelHandler, IpcChannelListener
import asyncio

class IpcWebSocketChannel(IpcChannel):
    """An accepted ``websockets`` connection wrapped as an ``IpcChannel``.

    Produced by ``IpcWebSocketListener`` for each authorized upgrade and
    handed to the dispatcher's per-channel handler. Text frames are
    silently skipped — the IPC protocol is binary-only; one stray text
    frame should not look like EOF to the handler. ``close()`` suppresses
    errors so the handler's teardown path is never masked by a cleanup
    failure.
    """
    def __init__(self, websocket: Any) -> None:
        self._websocket = websocket

    async def send(self, data: bytes) -> None:
        await self._websocket.send(data)

    async def recv(self) -> Optional[bytes]:
        import websockets.exceptions

        while True:
            try:
                frame = await self._websocket.recv()
            except websockets.exceptions.ConnectionClosed:
                return None

            if isinstance(frame, str):
                continue

            return frame

    async def close(self) -> None:
        try:
            await self._websocket.close()
        except Exception:
            pass

class IpcWebSocketListener(IpcChannelListener):
    """WebSocket-backed ``IpcChannelListener``.

    Used by the in-machine dispatcher entrypoint to accept N authorized
    connections from the host and hand each to a per-connection handler
    (``IpcDispatcher`` pairs it with subprocess bridging).

    Expected authorization:
    - the client sends ``Authorization: Bearer <token>`` on the WS upgrade;
    - the server rejects any upgrade whose token does not match
      ``auth_token`` (constant-time compare).
    """
    def __init__(
        self,
        auth_token: str,
        host: str = "0.0.0.0",
        port: int = 8000,
        ping_interval: Optional[float] = 30.0,
        ping_timeout: Optional[float] = 60.0,
    ) -> None:
        self.auth_token: str = auth_token
        self.host: str = host
        self.port: int = port
        self.ping_interval: Optional[float] = ping_interval
        self.ping_timeout: Optional[float] = ping_timeout

    async def serve(self, handler: IpcChannelHandler) -> None:
        import websockets

        async def _ws_handler(websocket) -> None:
            if not self._authorize(websocket):
                await websocket.close(code=4401, reason="unauthorized")
                return

            await handler(IpcWebSocketChannel(websocket))

        async with websockets.serve(
            _ws_handler,
            self.host,
            self.port,
            ping_interval=self.ping_interval,
            ping_timeout=self.ping_timeout,
            max_size=None,
        ):
            await asyncio.Future()

    def _authorize(self, websocket: Any) -> bool:
        import hmac

        header = websocket.request.headers.get("Authorization", "")

        if not header.lower().startswith("bearer "):
            return False

        auth_token = header[len("bearer "):].strip()

        return hmac.compare_digest(auth_token, self.auth_token)

class IpcWebSocketTransport(IpcChannel):
    """Host-side WS client used by ``ManagedMachine._attach`` to reach
    the in-machine dispatcher. Each successful ``connect()`` yields one
    channel that the dispatcher pairs with a fresh subprocess on the far
    side.
    """
    def __init__(
        self,
        url: str,
        auth_token: str,
        connect_timeout: float = 60.0,
        ping_interval: Optional[float] = 30.0,
        ping_timeout: Optional[float] = 60.0,
    ) -> None:
        self.url: str = url
        self.auth_token: str = auth_token
        self.connect_timeout: float = connect_timeout
        self.ping_interval: Optional[float] = ping_interval
        self.ping_timeout: Optional[float] = ping_timeout

        self._websocket = None

    async def connect(self) -> None:
        import websockets

        self._websocket = await asyncio.wait_for(
            websockets.connect(
                self.url,
                additional_headers={ "Authorization": f"Bearer {self.auth_token}" },
                ping_interval=self.ping_interval,
                ping_timeout=self.ping_timeout,
                max_size=None,
            ),
            timeout=self.connect_timeout,
        )

    async def send(self, message: bytes) -> None:
        if self._websocket is None:
            raise ConnectionError("ipc-websocket: send on closed transport")

        await self._websocket.send(message)

    async def recv(self) -> Optional[bytes]:
        import websockets.exceptions

        if self._websocket is None:
            return None

        try:
            frame = await self._websocket.recv()
        except websockets.exceptions.ConnectionClosed:
            return None

        if isinstance(frame, str):
            # Server shouldn't send text frames; treat as EOF for safety
            return None

        return frame

    async def close(self) -> None:
        if self._websocket is None:
            return

        try:
            await self._websocket.close()
        finally:
            self._websocket = None
