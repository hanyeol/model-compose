from __future__ import annotations

from typing import Optional
import os, socket, struct

# IPC frame prefix shared with IpcMessage: header_len + binary_len (BE u32).
_IPC_FRAME_PREFIX = struct.Struct(">II")
_IPC_FRAME_PREFIX_SIZE = _IPC_FRAME_PREFIX.size

class UnixSocketChannel:
    """Bidirectional length-prefixed bytes channel over a connected Unix domain socket.

    Mirrors `SubprocessPipeChannel`'s `send(bytes) -> None` / `recv() -> Optional[bytes]`
    / `close()` interface.

    Framing: callers pass complete `IpcMessage.serialize()` frames whose first
    8 bytes encode header_len + binary_len. `send` writes the blob as-is; `recv`
    reads the 8-byte prefix, then reads exactly `header_len + binary_len` more
    bytes and returns the full frame.

    Connection-oriented; one channel wraps exactly one accepted/connected socket.
    """
    def __init__(self, sock: socket.socket):
        self._sock = sock
        self._reader = sock.makefile("rb", buffering=0)
        self._writer = sock.makefile("wb", buffering=0)
        self._closed = False

    def send(self, message: bytes) -> None:
        if self._closed:
            raise RuntimeError("UnixSocketChannel is closed")

        self._writer.write(message)

    def recv(self) -> Optional[bytes]:
        if self._closed:
            return None

        prefix = self._read_exactly(_IPC_FRAME_PREFIX_SIZE)

        if prefix is None:
            return None

        header_length, binary_length = _IPC_FRAME_PREFIX.unpack(prefix)
        body = self._read_exactly(header_length + binary_length)

        if body is None:
            return None

        return prefix + body

    def close(self) -> None:
        if self._closed:
            return

        self._closed = True

        for resource in (self._reader, self._writer, self._sock):
            try:
                resource.close()
            except Exception:
                pass

    def _read_exactly(self, length: int) -> Optional[bytes]:
        buffer = bytearray()

        while len(buffer) < length:
            chunk = self._reader.read(length - len(buffer))

            if not chunk:
                return None

            buffer.extend(chunk)

        return bytes(buffer)

class UnixSocketListener:
    """Listening Unix domain socket helper.

    Owns the listening socket and its filesystem path. `accept()` returns one
    `UnixSocketChannel` per inbound connection. `close()` shuts down the listener
    and unlinks the socket file.
    """
    def __init__(self, path: str, mode: int = 0o600, backlog: int = 1):
        self.path = path

        self._sock: Optional[socket.socket] = None
        self._closed = False

        # Remove any stale socket file from a previous run before binding.
        try:
            if os.path.exists(path):
                os.unlink(path)
        except OSError:
            pass

        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.bind(path)
        os.chmod(path, mode)
        sock.listen(backlog)
        self._sock = sock

    def __enter__(self) -> UnixSocketListener:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def accept(self, timeout: Optional[float] = None) -> UnixSocketChannel:
        if self._sock is None:
            raise RuntimeError("UnixSocketListener is closed")

        self._sock.settimeout(timeout)

        try:
            conn, _ = self._sock.accept()
        finally:
            self._sock.settimeout(None)

        conn.settimeout(None)

        return UnixSocketChannel(conn)

    def close(self) -> None:
        if self._closed:
            return

        self._closed = True

        if self._sock is not None:
            try:
                self._sock.close()
            except Exception:
                pass

            self._sock = None
        try:
            if os.path.exists(self.path):
                os.unlink(self.path)
        except OSError:
            pass
