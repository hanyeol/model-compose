from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Any, Callable, Optional
import asyncio, socket

if TYPE_CHECKING:
    import paramiko

class SshChannelStream:
    """Async bytestream over a ``paramiko.Channel`` (SSH exec session).

    Returned by ``SshRuntimeTransport.open_channel``. Wraps a paramiko
    ``Channel`` obtained from ``exec_command``; frame assembly for the IPC
    wire protocol lives in ``IpcStreamChannel``, so this class exposes only
    raw ``send(bytes)`` / ``read(length)`` plus ``close()``.

    Wire:
    - **Send (host → remote)**: written to the exec channel's stdin stream.
    - **Read (remote → host)**: read from the exec channel's stdout stream.
      The remote worker is expected to carve off stdin/stdout as the IPC
      pair (see ``StdioPipeStream``), so stderr carries log output and
      does not corrupt the IPC stream.

    Stderr is always drained in the background — paramiko's exec channel
    buffers stderr per-session and the remote eventually blocks on write
    once that buffer fills, so leaving stderr unread would deadlock any
    log-chatty worker. ``stderr_sink`` lets the caller observe the chunks
    as they arrive (e.g. to forward them onto the host's stderr with a
    per-worker label); with no sink the drained bytes are discarded.

    paramiko ``Channel`` is blocking; every I/O call is dispatched to a thread
    so the caller stays on the event loop. ``SshClient`` already follows the
    same pattern for its own methods.
    """
    def __init__(
        self,
        channel: paramiko.Channel,
        stderr_sink: Optional[Callable[[bytes], Any]] = None,
    ) -> None:
        self.channel: paramiko.Channel = channel

        self._stderr_consumer = asyncio.create_task(self._consume_stderr(stderr_sink))
        self._closed = False

    async def send(self, data: bytes) -> None:
        if self._closed:
            raise RuntimeError("SshChannelStream is closed")

        await asyncio.to_thread(self.channel.sendall, data)

    async def read(self, length: int) -> Optional[bytes]:
        """Read exactly ``length`` bytes, or return ``None`` on EOF before
        the full amount is available."""
        if self._closed:
            return None

        buffer = bytearray()

        # Poll the channel in short slices so an outer `asyncio` cancel (e.g.
        # Ctrl+C → task cancellation) can land between slices. A naked
        # `asyncio.to_thread(channel.recv, ...)` would park a worker thread
        # inside paramiko's blocking read that no cancellation can unblock,
        # which keeps the `ThreadPoolExecutor.shutdown` loop at process exit
        # alive forever.
        self.channel.settimeout(0.5)

        while len(buffer) < length:
            if self._closed:
                return None

            try:
                chunk = await asyncio.to_thread(self.channel.recv, length - len(buffer))
            except socket.timeout:
                continue

            if not chunk:
                return None

            buffer.extend(chunk)

        return bytes(buffer)

    def close(self) -> None:
        if self._closed:
            return

        self._closed = True

        try:
            self.channel.close()
        except Exception:
            pass

    async def _consume_stderr(self, sink: Optional[Callable[[bytes], Any]]) -> None:
        self.channel.settimeout(0.5)

        while not self._closed:
            try:
                chunk = await asyncio.to_thread(self.channel.recv_stderr, 4096)
            except socket.timeout:
                continue
            except Exception:
                return

            if not chunk:
                return

            if sink is not None:
                try:
                    sink(chunk)
                except Exception:
                    # A broken sink must not stop the drain — the remote
                    # would block on the next stderr write.
                    pass
