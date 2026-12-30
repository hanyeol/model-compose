"""`ComponentOutputStreamIterator.on_idle`: fires when the consumer stops asking for chunks."""

from __future__ import annotations

import asyncio
from typing import List

import pytest

from mindor.core.component import streaming
from mindor.core.component.streaming import ComponentOutputStreamIterator

IDLE_TIMEOUT = 0.05


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def short_idle_timeout(monkeypatch):
    monkeypatch.setattr(streaming, "_STREAM_IDLE_TIMEOUT", IDLE_TIMEOUT)


async def _chunks(count: int, delay: float = 0.0):
    for index in range(count):
        await asyncio.sleep(delay)
        yield index


async def _on_terminated(event, error) -> None:
    pass


def _make_stream(source, idles: List[bool]) -> ComponentOutputStreamIterator:
    return ComponentOutputStreamIterator(source, _on_terminated, lambda: idles.append(True))


@pytest.mark.anyio
async def test_stream_that_is_never_read_becomes_idle():
    idles: List[bool] = []
    stream = _make_stream(_chunks(1), idles)
    await asyncio.sleep(IDLE_TIMEOUT * 2)

    assert idles == [ True ]
    await stream.aclose()


@pytest.mark.anyio
async def test_stream_abandoned_halfway_becomes_idle():
    idles: List[bool] = []
    iterator = aiter(_make_stream(_chunks(3), idles))
    await anext(iterator)
    await asyncio.sleep(IDLE_TIMEOUT * 2)

    assert idles == [ True ]
    await iterator.aclose()


@pytest.mark.anyio
async def test_slow_producer_is_not_idle():
    idles: List[bool] = []

    assert [ chunk async for chunk in _make_stream(_chunks(2, delay=IDLE_TIMEOUT * 2), idles) ] == [ 0, 1 ]
    assert idles == []


@pytest.mark.anyio
@pytest.mark.parametrize("read", [ True, False ], ids=[ "read-to-the-end", "closed" ])
async def test_finished_stream_does_not_become_idle(read):
    idles: List[bool] = []
    stream = _make_stream(_chunks(2), idles)

    if read:
        async for _ in stream:
            pass
    else:
        await stream.aclose()

    await asyncio.sleep(IDLE_TIMEOUT * 2)
    assert idles == []
