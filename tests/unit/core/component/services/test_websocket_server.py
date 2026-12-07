"""Tests for WebSocketServerAction and WebSocketClient, covering connection management,
message sending, frame receiving (single, collect, stream), connection lifecycle, output
rendering, and frame decoding."""

import asyncio
import json

import pytest

from unittest.mock import AsyncMock, MagicMock, patch

from mindor.core.component.services.websocket_server import WebSocketServerAction
from mindor.core.foundation.streaming.bytes import BytesStreamResource
from mindor.core.utils.transport.websocket_client import WebSocketClient, WebSocketConnection
from mindor.dsl.schema.action.impl.websocket_server import (
    WebSocketReceiveConfig,
    WebSocketReceiveFormat,
    WebSocketServerActionConfig,
)

from tests.async_helpers import make_mock_action_owner


@pytest.fixture
def anyio_backend():
    """Configure anyio to use asyncio backend."""
    return "asyncio"


# ---- Helpers ----

def make_connection(connected=True, frames=None):
    """Create a mock WebSocketConnection."""
    conn = AsyncMock(spec=WebSocketConnection)
    conn.is_connected.return_value = connected
    conn.close = AsyncMock()
    conn.send_message = AsyncMock()
    conn.send_bytes = AsyncMock()
    conn.websocket = MagicMock()
    conn.websocket.send = AsyncMock()

    if frames is not None:
        async def _receive_frames():
            for f in frames:
                yield f
        conn.receive_frames = _receive_frames

    return conn


def make_client(connection=None, params=None):
    """Create a WebSocketClient with a mocked _connect that returns a given connection."""
    client = WebSocketClient(base_url="ws://test", params=params)
    conn = connection or make_connection()
    client._connect = AsyncMock(return_value=conn)
    return client


def make_context(input_data=None, output=None):
    """Create a mock ComponentActionContext."""
    ctx = AsyncMock()
    ctx.render_variable = AsyncMock(side_effect=lambda v, **kw: v)
    ctx.register_source = MagicMock()
    return ctx


def make_action_config(
    path=None,
    params=None,
    headers=None,
    message=None,
    receive_format=WebSocketReceiveFormat.JSON,
    collect=False,
    streaming=False,
    timeout=None,
    output=None,
):
    """Create a WebSocketServerActionConfig."""
    return WebSocketServerActionConfig(
        path=path,
        params=params or {},
        headers=headers or {},
        message=message,
        receive=WebSocketReceiveConfig(
            format=receive_format, collect=collect, streaming=streaming, timeout=timeout
        ),
        output=output,
    )


# ---- WebSocketClient Tests ----

class TestWebSocketClient:
    """Tests for the WebSocketClient connection management logic."""

    @pytest.mark.anyio
    async def test_connect_default_creates_connection(self):
        """Default connect (no path/params/headers) creates and caches a connection."""
        conn = make_connection()
        client = make_client(conn)

        connection, owned = await client.connect()

        assert connection is conn
        assert owned is False
        client._connect.assert_awaited_once()

    @pytest.mark.anyio
    async def test_connect_default_reuses_connection(self):
        """Subsequent default connects reuse the cached connection."""
        conn = make_connection()
        client = make_client(conn)

        await client.connect()
        await client.connect()

        assert client._connect.await_count == 1

    @pytest.mark.anyio
    async def test_connect_default_reconnects_when_disconnected(self):
        """Default connect reconnects if the cached connection is disconnected."""
        conn = make_connection(connected=False)
        client = make_client(conn)
        client._connection = conn

        await client.connect()

        client._connect.assert_awaited_once()

    @pytest.mark.anyio
    async def test_connect_with_path_creates_owned(self):
        """Connect with path returns owned=True and a new connection."""
        conn = make_connection()
        client = make_client(conn)

        connection, owned = await client.connect(path="/chat")

        assert connection is conn
        assert owned is True
        client._connect.assert_awaited_once_with(
            path="/chat", params=None, headers=None, receive_timeout=None
        )

    @pytest.mark.anyio
    async def test_connect_with_params_creates_owned(self):
        """Connect with params returns owned=True."""
        conn = make_connection()
        client = make_client(conn)

        _, owned = await client.connect(params={"key": "val"})

        assert owned is True

    @pytest.mark.anyio
    async def test_connect_with_headers_creates_owned(self):
        """Connect with headers returns owned=True."""
        conn = make_connection()
        client = make_client(conn)

        _, owned = await client.connect(headers={"X-Key": "val"})

        assert owned is True

    @pytest.mark.anyio
    async def test_connect_merges_component_and_action_params(self):
        """Component-level params are merged with action-level params."""
        conn = make_connection()
        client = make_client(conn, params={"a": "1", "b": "2"})

        await client.connect(params={"b": "override", "c": "3"})

        call_kwargs = client._connect.call_args[1]
        assert call_kwargs["params"] == {"a": "1", "b": "override", "c": "3"}

    @pytest.mark.anyio
    async def test_connect_component_params_only_when_action_has_path(self):
        """When action specifies path but no params, component params are still sent."""
        conn = make_connection()
        client = make_client(conn, params={"token": "abc"})

        await client.connect(path="/stream")

        call_kwargs = client._connect.call_args[1]
        assert call_kwargs["params"] == {"token": "abc"}

    @pytest.mark.anyio
    async def test_close(self):
        """close() closes the cached connection and clears it."""
        conn = make_connection()
        client = make_client(conn)

        await client.connect()
        await client.close()

        conn.close.assert_awaited_once()
        assert client._connection is None

    @pytest.mark.anyio
    async def test_close_when_no_connection(self):
        """close() is safe when there is no cached connection."""
        client = make_client()
        await client.close()


# ---- WebSocketServerAction Tests ----

class TestWebSocketServerActionSend:
    """Tests for WebSocketServerAction message sending behavior."""

    @pytest.mark.anyio
    async def test_send_dict_uses_send_message(self):
        """Dict message is sent via send_message (JSON)."""
        conn = make_connection(frames=[])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(message={"type": "hello"}), client)

        ctx = make_context()

        await action.run(ctx)

        conn.send_message.assert_awaited_once_with({"type": "hello"})

    @pytest.mark.anyio
    async def test_send_list_uses_send_message(self):
        """List message is sent via send_message (JSON)."""
        conn = make_connection(frames=[])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(message=[1, 2, 3]), client)

        ctx = make_context()

        await action.run(ctx)

        conn.send_message.assert_awaited_once_with([1, 2, 3])

    @pytest.mark.anyio
    async def test_send_bytes_uses_send_bytes(self):
        """Bytes message is sent via send_bytes."""
        conn = make_connection(frames=[])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(message=b"\x00\x01"), client)

        ctx = make_context()

        await action.run(ctx)

        conn.send_bytes.assert_awaited_once_with(b"\x00\x01")

    @pytest.mark.anyio
    async def test_send_string_uses_websocket_send(self):
        """String message is sent via websocket.send."""
        conn = make_connection(frames=[])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(message="hello"), client)

        ctx = make_context()

        await action.run(ctx)

        conn.websocket.send.assert_awaited_once_with("hello")

    @pytest.mark.anyio
    async def test_no_send_when_message_is_none(self):
        """No send occurs when message is None."""
        conn = make_connection(frames=[])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(message=None), client)

        ctx = make_context()

        await action.run(ctx)

        conn.send_message.assert_not_awaited()
        conn.send_bytes.assert_not_awaited()
        conn.websocket.send.assert_not_awaited()


class TestWebSocketServerActionReceiveSingle:
    """Tests for receiving a single frame from the WebSocket server."""

    @pytest.mark.anyio
    async def test_receive_json_single(self):
        """Single JSON frame is parsed and returned."""
        conn = make_connection(frames=['{"key": "value"}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(receive_format=WebSocketReceiveFormat.JSON), client)

        ctx = make_context()

        result = await action.run(ctx)

        assert result == {"key": "value"}

    @pytest.mark.anyio
    async def test_receive_text_single(self):
        """Single text frame is returned as-is."""
        conn = make_connection(frames=["hello world"])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(receive_format=WebSocketReceiveFormat.TEXT), client)

        ctx = make_context()

        result = await action.run(ctx)

        assert result == "hello world"

    @pytest.mark.anyio
    async def test_receive_binary_single(self):
        """Single binary frame is wrapped in BytesStreamResource."""
        conn = make_connection(frames=[b"\x89PNG"])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(receive_format=WebSocketReceiveFormat.BINARY), client)

        ctx = make_context()

        result = await action.run(ctx)

        assert isinstance(result, BytesStreamResource)
        assert result.data == b"\x89PNG"

    @pytest.mark.anyio
    async def test_receive_json_skips_invalid(self):
        """Invalid JSON frames are skipped, returns first valid one."""
        conn = make_connection(frames=["not json", '{"valid": true}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(receive_format=WebSocketReceiveFormat.JSON), client)

        ctx = make_context()

        result = await action.run(ctx)

        assert result == {"valid": True}

    @pytest.mark.anyio
    async def test_receive_returns_none_on_empty(self):
        """Returns None when no frames are received."""
        conn = make_connection(frames=[])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(receive_format=WebSocketReceiveFormat.JSON), client)

        ctx = make_context()

        result = await action.run(ctx)

        assert result is None


class TestWebSocketServerActionReceiveCollect:
    """Tests for collect mode, which gathers all frames into a single result."""

    @pytest.mark.anyio
    async def test_collect_json(self):
        """Collect mode gathers all JSON frames into a list."""
        conn = make_connection(frames=['{"a":1}', '{"b":2}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(
            receive_format=WebSocketReceiveFormat.JSON, collect=True
        ), client)

        ctx = make_context()

        result = await action.run(ctx)

        assert result == [{"a": 1}, {"b": 2}]

    @pytest.mark.anyio
    async def test_collect_text(self):
        """Collect mode gathers all text frames into a list."""
        conn = make_connection(frames=["hello", "world"])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(
            receive_format=WebSocketReceiveFormat.TEXT, collect=True
        ), client)

        ctx = make_context()

        result = await action.run(ctx)

        assert result == ["hello", "world"]

    @pytest.mark.anyio
    async def test_collect_binary(self):
        """Collect mode concatenates all binary frames."""
        conn = make_connection(frames=[b"\x00\x01", b"\x02\x03"])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(
            receive_format=WebSocketReceiveFormat.BINARY, collect=True
        ), client)

        ctx = make_context()

        result = await action.run(ctx)

        assert isinstance(result, BytesStreamResource)
        assert result.data == b"\x00\x01\x02\x03"

    @pytest.mark.anyio
    async def test_collect_json_skips_invalid(self):
        """Collect mode skips invalid JSON frames."""
        conn = make_connection(frames=['{"ok":true}', "bad", '{"ok":false}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(
            receive_format=WebSocketReceiveFormat.JSON, collect=True
        ), client)

        ctx = make_context()

        result = await action.run(ctx)

        assert result == [{"ok": True}, {"ok": False}]


class TestWebSocketServerActionReceiveStream:
    """Tests for streaming mode, which yields frames as an async generator."""

    @pytest.mark.anyio
    async def test_stream_json(self):
        """Streaming mode yields each decoded JSON frame."""
        conn = make_connection(frames=['{"n":1}', '{"n":2}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(
            receive_format=WebSocketReceiveFormat.JSON, streaming=True, output="${response[]}"
        ), client)

        ctx = make_context()
        ctx.render_variable = AsyncMock(side_effect=lambda v, **kw: v)

        stream = await action.run(ctx)
        items = [item async for item in stream]

        assert len(items) == 2
        assert ctx.register_source.call_count == 2

    @pytest.mark.anyio
    async def test_stream_skips_invalid_json(self):
        """Streaming mode skips invalid JSON frames."""
        conn = make_connection(frames=["bad", '{"n":1}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(
            receive_format=WebSocketReceiveFormat.JSON, streaming=True, output="${response[]}"
        ), client)

        ctx = make_context()
        ctx.render_variable = AsyncMock(side_effect=lambda v, **kw: v)

        stream = await action.run(ctx)
        items = [item async for item in stream]

        assert len(items) == 1

    @pytest.mark.anyio
    async def test_streaming_true_returns_stream_generator(self):
        """streaming=True returns an async generator that yields decoded frames."""
        conn = make_connection(frames=['{"n":1}', '{"n":2}', '{"n":3}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(
            receive_format=WebSocketReceiveFormat.JSON, streaming=True
        ), client)

        ctx = make_context()
        ctx.render_variable = AsyncMock(side_effect=lambda v, **kw: v)

        stream = await action.run(ctx)
        assert hasattr(stream, "__aiter__")

        items = [item async for item in stream]
        assert items == [{"n": 1}, {"n": 2}, {"n": 3}]

        # register_source should be called per frame with a stream: scope.
        assert ctx.register_source.call_count == 3
        for call in ctx.register_source.call_args_list:
            assert call.args[0] == "response[]"
            assert call.kwargs.get("scope", "").startswith("stream:")

    @pytest.mark.anyio
    async def test_streaming_and_collect_conflict_raises(self):
        """Setting both streaming=True and collect=True raises ValueError."""
        conn = make_connection(frames=['{"n":1}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(
            receive_format=WebSocketReceiveFormat.JSON, streaming=True, collect=True
        ), client)

        ctx = make_context()

        with pytest.raises(ValueError, match="'collect' and 'streaming' cannot both be set"):
            await action.run(ctx)

    @pytest.mark.anyio
    async def test_streaming_false_uses_single(self):
        """streaming=False and collect=False takes the _receive_single path."""
        conn = make_connection(frames=['{"first": true}', '{"second": true}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(
            receive_format=WebSocketReceiveFormat.JSON, streaming=False, collect=False
        ), client)

        ctx = make_context()

        result = await action.run(ctx)

        # _receive_single returns only the first decoded frame.
        assert result == {"first": True}


class TestWebSocketServerActionConnectionLifecycle:
    """Tests for connection ownership and cleanup after action execution."""

    @pytest.mark.anyio
    async def test_default_connection_not_closed_after_run(self):
        """Default (non-owned) connection is not closed after action completes."""
        conn = make_connection(frames=['{"ok":true}'])
        client = make_client(conn)

        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(), client)
        ctx = make_context()

        await action.run(ctx)

        conn.close.assert_not_awaited()

    @pytest.mark.anyio
    async def test_owned_connection_closed_after_run(self):
        """Owned connection is closed after action completes."""
        conn = make_connection(frames=['{"ok":true}'])
        client = make_client(conn)

        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(path="/custom"), client)
        ctx = make_context()

        await action.run(ctx)

        conn.close.assert_awaited_once()

    @pytest.mark.anyio
    async def test_owned_connection_closed_on_error(self):
        """Owned connection is closed when an exception occurs."""
        conn = make_connection()
        conn.send_message = AsyncMock(side_effect=RuntimeError("send failed"))
        client = make_client(conn)

        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(path="/custom", message={"fail": True}), client)
        ctx = make_context()

        with pytest.raises(RuntimeError, match="send failed"):
            await action.run(ctx)

        conn.close.assert_awaited_once()

    @pytest.mark.anyio
    async def test_default_connection_not_closed_on_error(self):
        """Default connection is not closed when an exception occurs."""
        conn = make_connection()
        conn.send_message = AsyncMock(side_effect=RuntimeError("send failed"))
        client = make_client(conn)

        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(message={"fail": True}), client)
        ctx = make_context()

        with pytest.raises(RuntimeError, match="send failed"):
            await action.run(ctx)

        conn.close.assert_not_awaited()


class TestWebSocketServerActionOutput:
    """Tests for output template rendering after receiving a response."""

    @pytest.mark.anyio
    async def test_output_template_rendered(self):
        """When output is set, render_variable is called with the output template."""
        conn = make_connection(frames=['{"data": "test"}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(output="${response.data}"), client)

        ctx = make_context()
        ctx.render_variable = AsyncMock(side_effect=lambda v, **kw: v)

        await action.run(ctx)

        ctx.register_source.assert_called_once_with("response", {"data": "test"})

    @pytest.mark.anyio
    async def test_no_output_returns_raw_response(self):
        """When output is None, the raw response is returned."""
        conn = make_connection(frames=['{"raw": true}'])
        client = make_client(conn)
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(output=None), client)

        ctx = make_context()

        result = await action.run(ctx)

        assert result == {"raw": True}


class TestDecodeFrame:
    """Tests for the _decode_frame helper that parses individual WebSocket frames."""

    def test_json_valid(self):
        """Valid JSON string is decoded into a dict."""
        client = make_client()
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(), client)
        assert action._decode_frame('{"a":1}', WebSocketReceiveFormat.JSON) == {"a": 1}

    def test_json_invalid(self):
        """Invalid JSON string returns None."""
        client = make_client()
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(), client)
        assert action._decode_frame("not json", WebSocketReceiveFormat.JSON) is None

    def test_text(self):
        """Text frame is returned as-is."""
        client = make_client()
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(), client)
        assert action._decode_frame("hello", WebSocketReceiveFormat.TEXT) == "hello"

    def test_binary(self):
        """Binary frame is returned as-is."""
        client = make_client()
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(), client)
        assert action._decode_frame(b"\x00", WebSocketReceiveFormat.BINARY) == b"\x00"

    def test_type_mismatch_returns_none(self):
        """Mismatched frame type and format returns None."""
        client = make_client()
        action = WebSocketServerAction(make_mock_action_owner(), make_action_config(), client)
        assert action._decode_frame(b"\x00", WebSocketReceiveFormat.JSON) is None
        assert action._decode_frame("text", WebSocketReceiveFormat.BINARY) is None
        assert action._decode_frame(b"\x00", WebSocketReceiveFormat.TEXT) is None
