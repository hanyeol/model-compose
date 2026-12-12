"""Tests for ``SubprocessPipeStream`` — raw sync bytestream over two OS
pipe fds.

The channel exposes ``send(bytes)`` and ``read(length)``. Frame assembly
lives at the ``IpcStreamChannel`` layer; these tests only exercise the
raw byte I/O contract.
"""

from __future__ import annotations

import os

import pytest

from mindor.core.utils.streams.subprocess_pipe import SubprocessPipeStream


def _make_pair():
    a_r, a_w = os.pipe()
    b_r, b_w = os.pipe()
    try:
        parent = SubprocessPipeStream(request_fd=b_r, response_fd=a_w)
        child  = SubprocessPipeStream(request_fd=a_r, response_fd=b_w)
    except Exception:
        for fd in (a_r, a_w, b_r, b_w):
            try:
                os.close(fd)
            except OSError:
                pass
        raise
    return parent, child


class TestSubprocessPipeStream:
    def test_send_read_single_blob(self):
        parent, child = _make_pair()
        try:
            data = b"hello"
            parent.send(data)
            assert child.read(len(data)) == data
        finally:
            parent.close()
            child.close()

    def test_bidirectional_send_read(self):
        parent, child = _make_pair()
        try:
            parent.send(b"ping")
            assert child.read(4) == b"ping"

            child.send(b"pong")
            assert parent.read(4) == b"pong"
        finally:
            parent.close()
            child.close()

    def test_multiple_sends_read_in_order(self):
        parent, child = _make_pair()
        try:
            parent.send(b"first")
            parent.send(b"second")
            parent.send(b"third")
            assert child.read(5) == b"first"
            assert child.read(6) == b"second"
            assert child.read(5) == b"third"
        finally:
            parent.close()
            child.close()

    def test_read_returns_none_when_peer_closes(self):
        parent, child = _make_pair()
        try:
            child.close()  # peer goes away
            assert parent.read(1) is None
        finally:
            parent.close()

    def test_read_returns_none_after_close(self):
        a_r, a_w = os.pipe()
        b_r, b_w = os.pipe()
        try:
            channel = SubprocessPipeStream(request_fd=b_r, response_fd=a_w)
        except Exception:
            for fd in (a_r, a_w, b_r, b_w):
                try:
                    os.close(fd)
                except OSError:
                    pass
            raise

        channel.close()
        # Other side fds are no longer needed.
        for fd in (a_r, b_w):
            try:
                os.close(fd)
            except OSError:
                pass

        assert channel.read(1) is None

    def test_send_after_close_raises(self):
        a_r, a_w = os.pipe()
        b_r, b_w = os.pipe()
        try:
            channel = SubprocessPipeStream(request_fd=b_r, response_fd=a_w)
        except Exception:
            for fd in (a_r, a_w, b_r, b_w):
                try:
                    os.close(fd)
                except OSError:
                    pass
            raise

        channel.close()
        for fd in (a_r, b_w):
            try:
                os.close(fd)
            except OSError:
                pass

        with pytest.raises(RuntimeError, match="closed"):
            channel.send(b"x")

    def test_close_is_idempotent(self):
        parent, child = _make_pair()
        try:
            parent.close()
            parent.close()  # second close must not raise
        finally:
            child.close()

    def test_context_manager_closes(self):
        a_r, a_w = os.pipe()
        b_r, b_w = os.pipe()
        try:
            with SubprocessPipeStream(request_fd=b_r, response_fd=a_w) as ch:
                ch.send(b"hi")  # opens fine
            # After exit, send must raise.
            with pytest.raises(RuntimeError, match="closed"):
                ch.send(b"x")
        finally:
            for fd in (a_r, b_w):
                try:
                    os.close(fd)
                except OSError:
                    pass
