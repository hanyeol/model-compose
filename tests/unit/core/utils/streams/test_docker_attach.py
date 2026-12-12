"""Unit tests for ``DockerAttachStream``.

The channel wraps a docker ``attach`` socket and:
- Writes bytes verbatim to the socket (stdin → container).
- Demultiplexes 8-byte framed stdout/stderr (container → host) and
  returns stdout payload via ``read(length)``. Stderr frames are
  dropped (they carry user-code logs that ``docker logs`` captures).

We don't need a real docker daemon — ``socket.socketpair()`` plays both
sides of the wire.
"""

from __future__ import annotations

import socket
import struct
import threading
from typing import List, Optional

import pytest

from mindor.core.utils.streams.docker_attach import DockerAttachStream

_FRAME_HEADER = struct.Struct(">BxxxL")
_STDOUT = 1
_STDERR = 2


def _mux(stream: int, payload: bytes) -> bytes:
    """Docker attach non-TTY mux frame around a stdout/stderr payload."""
    return _FRAME_HEADER.pack(stream, len(payload)) + payload


def _pair():
    """Return (channel_sock, peer_sock). The channel side is wrapped in
    ``DockerAttachStream``; the peer side acts as the docker daemon."""
    a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    return a, b


class TestSend:
    def test_send_writes_bytes_verbatim(self):
        a, b = _pair()
        try:
            channel = DockerAttachStream(a)
            data = b"arbitrary-payload"
            channel.send(data)
            assert b.recv(1024) == data
        finally:
            a.close(); b.close()

    def test_send_after_close_raises(self):
        a, b = _pair()
        try:
            channel = DockerAttachStream(a)
            channel.close()
            with pytest.raises(RuntimeError, match="closed"):
                channel.send(b"x")
        finally:
            try: b.close()
            except OSError: pass


class TestRead:
    def test_read_demuxes_stdout_payload(self):
        a, b = _pair()
        try:
            channel = DockerAttachStream(a)
            data = b"hello"
            b.sendall(_mux(_STDOUT, data))
            assert channel.read(len(data)) == data
        finally:
            a.close(); b.close()

    def test_read_drops_stderr_frames(self):
        """Stderr is user-code log noise; the channel must transparently
        skip stderr frames and surface only stdout payload."""
        a, b = _pair()
        try:
            channel = DockerAttachStream(a)
            data = b"ipc-message"
            b.sendall(_mux(_STDERR, b"loaded model\n"))
            b.sendall(_mux(_STDERR, b"warming up\n"))
            b.sendall(_mux(_STDOUT, data))
            assert channel.read(len(data)) == data
        finally:
            a.close(); b.close()

    def test_read_handles_payload_split_across_stdout_frames(self):
        """A caller's requested length can span multiple stdout mux frames —
        the daemon's framing is unrelated to the caller's read boundary."""
        a, b = _pair()
        try:
            channel = DockerAttachStream(a)
            data = b"hello world"
            # Split the payload into three arbitrary chunks across mux frames.
            b.sendall(_mux(_STDOUT, data[:3]))
            b.sendall(_mux(_STDOUT, data[3:9]))
            b.sendall(_mux(_STDOUT, data[9:]))
            assert channel.read(len(data)) == data
        finally:
            a.close(); b.close()

    def test_read_slices_across_multiple_reads(self):
        """A single stdout mux frame covering multiple caller reads should
        be served piecewise from the channel's internal buffer."""
        a, b = _pair()
        try:
            channel = DockerAttachStream(a)
            b.sendall(_mux(_STDOUT, b"first" + b"second"))
            assert channel.read(5) == b"first"
            assert channel.read(6) == b"second"
        finally:
            a.close(); b.close()

    def test_read_returns_none_on_clean_eof(self):
        a, b = _pair()
        try:
            channel = DockerAttachStream(a)
            b.shutdown(socket.SHUT_WR); b.close()
            assert channel.read(1) is None
        finally:
            a.close()

    def test_read_returns_none_on_eof_mid_frame(self):
        """If the peer drops the connection mid-frame we surface EOF."""
        a, b = _pair()
        try:
            channel = DockerAttachStream(a)
            # Send only partial payload inside a mux frame, then EOF.
            b.sendall(_mux(_STDOUT, b"partia"))
            b.shutdown(socket.SHUT_WR); b.close()
            assert channel.read(10) is None
        finally:
            a.close()

    def test_read_drops_zero_length_mux_frames(self):
        """Daemons occasionally emit empty frames as keepalives; ignore them."""
        a, b = _pair()
        try:
            channel = DockerAttachStream(a)
            data = b"payload"
            b.sendall(_mux(_STDOUT, b""))
            b.sendall(_mux(_STDOUT, data))
            assert channel.read(len(data)) == data
        finally:
            a.close(); b.close()


class TestUnwrap:
    """The docker SDK historically returned a SocketIO wrapper. We accept
    either it or a raw socket."""
    def test_unwraps_object_with_underscore_sock(self):
        a, b = _pair()
        try:
            class _Wrapper:
                def __init__(self, sock):
                    self._sock = sock
            channel = DockerAttachStream(_Wrapper(a))
            channel.send(b"hi")
            assert b.recv(1024) == b"hi"
        finally:
            a.close(); b.close()


class TestThreaded:
    """Confirm the channel survives concurrent send/read from different
    threads (the typical run_in_executor pattern)."""
    def test_concurrent_send_and_read(self):
        a, b = _pair()
        results: List[Optional[bytes]] = []

        try:
            channel = DockerAttachStream(a)

            def reader():
                while True:
                    chunk = channel.read(4)
                    results.append(chunk)
                    if chunk is None:
                        return

            t = threading.Thread(target=reader, daemon=True)
            t.start()

            channel.send(b"ping")
            b.sendall(_mux(_STDOUT, b"pong"))
            channel.send(b"pin2")
            b.sendall(_mux(_STDOUT, b"pon2"))
            b.shutdown(socket.SHUT_WR); b.close()

            t.join(timeout=2.0)
            assert results == [b"pong", b"pon2", None]
        finally:
            a.close()
