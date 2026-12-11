from __future__ import annotations

from typing import IO, Optional
import os

class SubprocessPipeStream:
    """Sync bytestream over a pair of OS pipe file descriptors inherited
    by a subprocess.

    ``request_fd`` is read for incoming bytes, ``response_fd`` is written
    to for outgoing bytes. The constructor takes ownership of the fds and
    closes them on ``.close()``. Frame assembly lives in ``IpcStreamChannel``;
    this class exposes only raw ``send(bytes)`` / ``read(length)``.
    """
    def __init__(self, request_fd: int, response_fd: int):
        self._reader: IO[bytes] = os.fdopen(request_fd, "rb", buffering=0)
        self._writer: IO[bytes] = os.fdopen(response_fd, "wb", buffering=0)
        self._closed = False

    def __enter__(self) -> SubprocessPipeStream:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def send(self, data: bytes) -> None:
        if self._closed:
            raise RuntimeError("SubprocessPipeStream is closed")

        self._writer.write(data)

    def read(self, length: int) -> Optional[bytes]:
        """Read exactly ``length`` bytes, or return ``None`` on EOF before
        the full amount is available."""
        if self._closed:
            return None

        buffer = bytearray()

        while len(buffer) < length:
            chunk = self._reader.read(length - len(buffer))

            if not chunk:
                return None

            buffer.extend(chunk)

        return bytes(buffer)

    def close(self) -> None:
        if self._closed:
            return

        self._closed = True

        try:
            self._reader.close()
        except Exception:
            pass
        try:
            self._writer.close()
        except Exception:
            pass
