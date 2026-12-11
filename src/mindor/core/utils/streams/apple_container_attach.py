from __future__ import annotations

from typing import Optional
import asyncio

class AppleContainerAttachStream:
    """Async bytestream over a ``container start -a -i`` subprocess.

    The subprocess's stdin/stdout become the channel's write/read ends.
    stderr is drained separately into the manager's log so it does not
    corrupt the IPC stream. Frame assembly for the IPC wire protocol lives
    in ``IpcStreamChannel``; this class exposes only raw ``send(bytes)`` /
    ``read(length)``.
    """
    def __init__(self, process: asyncio.subprocess.Process):
        if process.stdin is None or process.stdout is None:
            raise RuntimeError("AppleContainerAttachStream requires stdin and stdout pipes")

        self._process: asyncio.subprocess.Process = process
        self._stdin: asyncio.StreamWriter = process.stdin
        self._stdout: asyncio.StreamReader = process.stdout
        self._closed = False

    async def send(self, data: bytes) -> None:
        if self._closed:
            raise RuntimeError("AppleContainerAttachStream is closed")

        self._stdin.write(data)
        await self._stdin.drain()

    async def read(self, length: int) -> Optional[bytes]:
        """Read exactly ``length`` bytes, or return ``None`` on EOF before
        the full amount is available."""
        if self._closed:
            return None

        try:
            return await self._stdout.readexactly(length)
        except asyncio.IncompleteReadError:
            return None

    def close(self) -> None:
        if self._closed:
            return

        self._closed = True

        try:
            self._stdin.close()
        except Exception:
            pass

        if self._process.returncode is None:
            try:
                self._process.terminate()
            except Exception:
                pass
