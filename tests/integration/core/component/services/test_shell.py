"""Tests for the LocalShellAction, covering non-streaming and streaming modes."""

import sys
from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from mindor.core.component.context import ComponentActionContext
from mindor.core.component.services.shell.drivers.local import LocalShellAction
from mindor.core.foundation.streaming.iterators import StreamChunkIterator
from mindor.dsl.schema.action import LocalShellActionConfig
from tests.async_helpers import make_mock_action_owner


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _make_context() -> ComponentActionContext:
    ctx = MagicMock(spec=ComponentActionContext)
    ctx.cancellation_token = None
    sources: dict = {}

    def register_source(key: str, value: Any, scope: Any = None) -> None:
        sources[key] = value
    ctx.register_source = MagicMock(side_effect=register_source)

    async def render_variable(value, **kwargs):
        if isinstance(value, str):
            if value == "${result[]}":
                return sources.get("result[]")
            if value == "${result}":
                return sources.get("result")
        return value

    ctx.render_variable = AsyncMock(side_effect=render_variable)

    from mindor.core.foundation.variable.array import ArrayValue

    async def render_array(value, **kwargs):
        if isinstance(value, list):
            return ArrayValue(value)
        return value
    ctx.render_array = AsyncMock(side_effect=render_array)

    async def render_text(value, **kwargs):
        return value
    ctx.render_text = AsyncMock(side_effect=render_text)

    return ctx


def _make_action(output: Any = None, **kwargs) -> LocalShellAction:
    payload = {"command": ["echo", "hello"], **kwargs}
    if output is not None:
        payload["output"] = output
    config = LocalShellActionConfig(**payload)
    return LocalShellAction(make_mock_action_owner(), config, base_dir=None, env=None)


class TestNonStreamingMode:
    @pytest.mark.anyio
    async def test_simple_echo(self):
        action = _make_action()
        ctx = _make_context()

        result = await action.run(ctx)

        assert isinstance(result, dict)
        assert result["stdout"] == "hello"
        assert result["exit_code"] == 0

    @pytest.mark.anyio
    async def test_multiline_output_collected(self):
        action = _make_action(command=[sys.executable, "-c", "print('a'); print('b'); print('c')"])
        ctx = _make_context()

        result = await action.run(ctx)

        assert result["stdout"] == "a\nb\nc"
        assert result["exit_code"] == 0

    @pytest.mark.anyio
    async def test_nonzero_exit_code_captured(self):
        action = _make_action(command=[sys.executable, "-c", "import sys; sys.exit(7)"])
        ctx = _make_context()

        result = await action.run(ctx)

        assert result["exit_code"] == 7


class TestStdin:
    @pytest.mark.anyio
    async def test_stdin_string_is_piped(self):
        action = _make_action(
            command=[sys.executable, "-c", "import sys; sys.stdout.write(sys.stdin.read().upper())"],
            stdin="hello",
        )
        ctx = _make_context()

        result = await action.run(ctx)

        assert result["stdout"] == "HELLO"
        assert result["exit_code"] == 0

    @pytest.mark.anyio
    async def test_stdin_bytes_are_piped(self):
        action = _make_action(
            command=[sys.executable, "-c", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"],
            stdin=b"raw-bytes",
        )
        ctx = _make_context()

        result = await action.run(ctx)

        assert result["stdout"] == "raw-bytes"

    @pytest.mark.anyio
    async def test_stdin_fragmented_stream_is_piped_without_collecting(self):
        chunks = [b"part-1\n", b"part-2\n", b"part-3\n"]
        delivered: list = []

        async def _source():
            for chunk in chunks:
                delivered.append(chunk)
                yield chunk

        action = _make_action(
            command=[sys.executable, "-c", "import sys; sys.stdout.write(sys.stdin.read())"],
            stdin=StreamChunkIterator(_source(), is_fragmented=True),
        )
        ctx = _make_context()

        result = await action.run(ctx)

        assert result["stdout"] == "part-1\npart-2\npart-3"
        assert delivered == chunks

    @pytest.mark.anyio
    async def test_stdin_streaming_mode(self):
        action = _make_action(
            command=[sys.executable, "-c", "import sys\nfor line in sys.stdin:\n    sys.stdout.write(line.upper())\n    sys.stdout.flush()"],
            stdin="a\nb\nc\n",
            streaming=True,
        )
        ctx = _make_context()

        result = await action.run(ctx)
        items = [item async for item in result]

        assert items == ["A\n", "B\n", "C\n"]


class TestStreamingMode:
    @pytest.mark.anyio
    async def test_streaming_yields_lines_as_iterator(self):
        action = _make_action(
            command=[sys.executable, "-c", "print('a'); print('b'); print('c')"],
            streaming=True,
        )
        ctx = _make_context()

        result = await action.run(ctx)

        from collections.abc import AsyncIterable
        assert isinstance(result, AsyncIterable)
        items = [item async for item in result]
        assert items == ["a\n", "b\n", "c\n"]

    @pytest.mark.anyio
    async def test_streaming_empty_output(self):
        action = _make_action(command=[sys.executable, "-c", "pass"], streaming=True)
        ctx = _make_context()

        result = await action.run(ctx)

        items = [item async for item in result]
        assert items == []
