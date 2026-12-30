"""The Redis queue subscriber's background loops must survive an outage and say so.

They used to swallow every error: a subscriber cut off from Redis looked idle, and
its cancel listener ended for good, so remote cancels were ignored until a restart.
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any, List, Tuple
from unittest.mock import AsyncMock, MagicMock

import pytest

from mindor.core.controller.adapters.services.queue_subscriber.drivers.redis import RedisCommonQueueSubscriberControllerAdapterService
from mindor.dsl.schema.controller import RedisQueueSubscriberControllerAdapterConfig


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def logs(monkeypatch) -> List[Tuple[str, str]]:
    records: List[Tuple[str, str]] = []

    class _Recorder:
        def __getattr__(self, level: str):
            return lambda message, *args, **kwargs: records.append((level, message % args if args else message))

    monkeypatch.setattr(sys.modules[RedisCommonQueueSubscriberControllerAdapterService.__module__], "logging", _Recorder())

    return records


@pytest.fixture
def no_delay(monkeypatch):
    sleep = asyncio.sleep
    monkeypatch.setattr(asyncio, "sleep", lambda _: sleep(0))


class _PubSub:
    def __init__(self, messages: List[Any]):
        self.messages = messages

    async def subscribe(self, _):
        pass

    async def listen(self):
        for message in self.messages:
            if isinstance(message, Exception):
                raise message
            yield { "type": "message", "data": message }

        await asyncio.Event().wait()

    unsubscribe = aclose = AsyncMock()


def _make_service(client: Any) -> RedisCommonQueueSubscriberControllerAdapterService:
    config = RedisQueueSubscriberControllerAdapterConfig(type="queue-subscriber", driver="redis", name="q")
    service = RedisCommonQueueSubscriberControllerAdapterService(config, MagicMock(cancel_workflow=AsyncMock()), daemon=False)
    service._client = client

    return service


async def _run_until(loop, condition) -> None:
    async def _wait() -> None:
        while not condition():
            await asyncio.sleep(0)

    task = asyncio.ensure_future(loop)

    try:
        await asyncio.wait_for(_wait(), timeout=2)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


def _failing_pops(*results: Any):
    results = list(results)

    async def _brpop(*args, **kwargs):
        if not results:
            await asyncio.Event().wait()

        result = results.pop(0)

        if isinstance(result, Exception):
            raise result

        return result

    return MagicMock(brpop=_brpop, results=results)


@pytest.mark.anyio
async def test_worker_reports_each_outage_once(logs, no_delay):
    client = _failing_pops(ConnectionError("down"), ConnectionError("down"), None, ConnectionError("down"))
    await _run_until(_make_service(client)._consumer_loop(0, [ "q:wf" ]), lambda: not client.results and len(logs) >= 2)

    assert logs == [ ("error", "Queue subscriber worker 0 failed, retrying: ConnectionError: down") ] * 2


@pytest.mark.anyio
async def test_worker_reports_a_message_it_drops(logs, no_delay):
    await _run_until(_make_service(_failing_pops((b"q:wf", b"{bad")))._consumer_loop(0, [ "q:wf" ]), lambda: logs)

    assert logs[0][0] == "warning" and "malformed message from 'q:wf'" in logs[0][1]


@pytest.mark.anyio
async def test_cancel_listener_resumes_after_an_outage(logs, no_delay):
    sessions = [ _PubSub([ ConnectionError("down") ]), _PubSub([ json.dumps({ "task_id": "t1" }) ]) ]
    service = _make_service(MagicMock(pubsub=lambda: sessions.pop(0)))
    service._active_task_ids.add("t1")
    await _run_until(service._cancel_listener_loop(), lambda: service.controller.cancel_workflow.await_count)

    service.controller.cancel_workflow.assert_awaited_once_with("t1", wait_for_completion=False)
    assert logs == [ ("error", "Queue subscriber cancel listener failed, retrying: ConnectionError: down") ]
