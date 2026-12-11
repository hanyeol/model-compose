from __future__ import annotations

from typing import BinaryIO, Optional
import os, sys

class StdioPipeStream:
    """Sync bytestream over the stdio pipe handles (``BinaryIO`` × 2).

    Side-agnostic — the handles can be fd 0/1 on the worker side (via
    ``create_stdio_pipe_stream()``) or ``subprocess.PIPE`` handles on the
    parent side. Frame assembly lives in ``IpcStreamChannel``; this class
    exposes only raw ``send(bytes)`` / ``read(length)``.
    """
    def __init__(self, pipe_in: BinaryIO, pipe_out: BinaryIO) -> None:
        self.pipe_in: BinaryIO = pipe_in
        self.pipe_out: BinaryIO = pipe_out

        self._closed: bool = False

    def send(self, data: bytes) -> None:
        if self._closed:
            raise RuntimeError("StdioPipeStream is closed")

        self.pipe_out.write(data)
        self.pipe_out.flush()

    def read(self, length: int) -> Optional[bytes]:
        """Read exactly ``length`` bytes, or return ``None`` on EOF before
        the full amount is available."""
        if self._closed:
            return None

        buffer = bytearray()

        while len(buffer) < length:
            chunk = self.pipe_in.read(length - len(buffer))

            if not chunk:
                return None

            buffer.extend(chunk)

        return bytes(buffer)

    def close(self) -> None:
        if self._closed:
            return

        self._closed = True

        for resource in (self.pipe_in, self.pipe_out):
            try:
                resource.close()
            except Exception:
                pass

def create_stdio_pipe_stream() -> StdioPipeStream:
    """Worker-side bootstrap: carve off fd 0/1 as the IPC pair, then
    redirect fd 0/1 to stderr so user-code ``print(...)`` cannot corrupt
    the IPC stream. Call once per worker process."""
    ipc_in_fd = os.dup(0)
    ipc_out_fd = os.dup(1)

    os.dup2(2, 0)
    os.dup2(2, 1)

    try:
        sys.stdin = os.fdopen(0, "r")
        sys.stdout = os.fdopen(1, "w", buffering=1)
    except Exception:
        # Redirected fds still work for raw writes; only the buffered
        # `print` path is degraded.
        pass

    return StdioPipeStream(
        os.fdopen(ipc_in_fd, "rb", buffering=0),
        os.fdopen(ipc_out_fd, "wb", buffering=0),
    )
