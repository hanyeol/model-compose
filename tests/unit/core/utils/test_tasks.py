"""Unit tests for `gather_or_cancel`."""

from __future__ import annotations

import asyncio

import pytest

from mindor.core.utils.tasks import gather_or_cancel


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def _value(value, delay: float = 0.0):
    await asyncio.sleep(delay)
    return value


async def _fail(error: Exception, delay: float = 0.0):
    await asyncio.sleep(delay)
    raise error


class TestGatherOrCancel:
    @pytest.mark.anyio
    async def test_returns_results_in_argument_order(self):
        assert await gather_or_cancel(_value("a", 0.02), _value("b")) == [ "a", "b" ]

    @pytest.mark.anyio
    async def test_no_awaitables(self):
        assert await gather_or_cancel() == []

    @pytest.mark.anyio
    async def test_failure_cancels_siblings_and_waits_for_their_cleanup(self):
        events = []

        async def _sibling():
            try:
                await asyncio.sleep(30)
                events.append("finished")
            except asyncio.CancelledError:
                await asyncio.sleep(0.02) # e.g. killing a subprocess
                events.append("cleaned up")
                raise

        error = ValueError("boom")

        with pytest.raises(ValueError) as raised:
            await asyncio.wait_for(gather_or_cancel(_sibling(), _fail(error, 0.01)), timeout=5)

        assert raised.value is error
        assert events == [ "cleaned up" ]

    @pytest.mark.anyio
    async def test_outer_cancellation_reaches_every_child_once(self):
        cancellations = []

        async def _child(name: str):
            try:
                await asyncio.sleep(30)
            except asyncio.CancelledError:
                cancellations.append(name)
                await asyncio.sleep(0.02) # a second cancel() would interrupt this cleanup
                cancellations.append(f"{name} cleaned up")
                raise

        task = asyncio.create_task(gather_or_cancel(_child("a"), _child("b")))
        await asyncio.sleep(0.01)
        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

        assert sorted(cancellations) == [ "a", "a cleaned up", "b", "b cleaned up" ]
