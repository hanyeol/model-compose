from __future__ import annotations

from typing import Optional
import socket, struct

# Docker's attach stream multiplex header format (non-TTY mode):
#   8 bytes: { stream_type:u8, pad:u24, length:u32 (big endian) }
#   payload: `length` bytes
# stream_type: 1 = stdout, 2 = stderr (0 = stdin is never received this way).
_FRAME_HEADER = struct.Struct(">BxxxL")
_STDOUT = 1

class DockerAttachStream:
    """Sync bytestream over a docker ``attach`` socket, demultiplexing
    the daemon's stdout/stderr mux frames.

    Wire:
    - **Send (host → container)**: written directly to the attach socket.
      Docker forwards the bytes verbatim to the container's stdin.
    - **Read (container → host)**: docker frames stdout/stderr with an
      8-byte multiplex header (non-TTY mode). ``read`` demultiplexes and
      returns only stdout payload bytes, dropping stderr frames (which
      carry user logs — the caller can subscribe via ``docker logs`` or a
      sidecar stream if needed).

    Frame assembly for the IPC wire protocol lives in ``IpcStreamChannel``;
    this class exposes only raw ``send(bytes)`` / ``read(length)``. The
    container is expected to be started with ``tty=False, stdin_open=True``
    so the daemon emits framed output.
    """
    def __init__(self, sock):
        # `sock` may be the raw socket object returned by docker SDK's
        # `attach_socket`, or a SocketIO-like wrapper. We unwrap to the
        # underlying socket so blocking recv works predictably across SDK
        # versions.
        if hasattr(sock, "_sock"):
            sock = sock._sock

        self._sock: socket.socket = sock
        self._closed = False
        self._recv_buffer = bytearray()

    def send(self, data: bytes) -> None:
        if self._closed:
            raise RuntimeError("DockerAttachStream is closed")

        # Docker daemon forwards stdin bytes verbatim.
        self._sock.sendall(data)

    def read(self, length: int) -> Optional[bytes]:
        """Read exactly ``length`` bytes of demuxed stdout payload from the
        wire. Returns ``None`` on EOF before the full amount is available."""
        if self._closed:
            return None

        buffer = bytearray()

        while len(buffer) < length:
            if not self._recv_buffer:
                payload = self._read_one_stdout_frame()

                if payload is None:
                    self._closed = True
                    return None

                self._recv_buffer.extend(payload)

            take = min(length - len(buffer), len(self._recv_buffer))
            buffer.extend(self._recv_buffer[:take])
            del self._recv_buffer[:take]

        return bytes(buffer)

    def close(self) -> None:
        if self._closed:
            return

        self._closed = True

        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        try:
            self._sock.close()
        except OSError:
            pass

    def _read_one_stdout_frame(self) -> Optional[bytes]:
        """Read the next non-TTY mux frame and return its payload iff it is a
        stdout frame. Stderr frames are dropped (user code logs)."""
        while True:
            header = self._read_sock_exactly(8)

            if header is None:
                return None

            stream_type, length = _FRAME_HEADER.unpack(header)

            if length == 0:
                continue

            payload = self._read_sock_exactly(length)

            if payload is None:
                return None

            if stream_type == _STDOUT:
                return payload
            # stderr (or any other stream) → drop and keep reading.

    def _read_sock_exactly(self, length: int) -> Optional[bytes]:
        buffer = bytearray()

        while len(buffer) < length:
            chunk = self._sock.recv(length - len(buffer))

            if not chunk:
                return None

            buffer.extend(chunk)

        return bytes(buffer)
