"""Known defects: durability of the Redis-backed workflow queue.

Tests taking `redis_url` need a real Redis on localhost:6379 and are skipped
without one, like the rest of the queue suite.
"""

from __future__ import annotations

import asyncio
import socket
from typing import Any, Dict, List, Optional

import pytest
import ulid

from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.controller.adapters.services.queue_subscriber.drivers.redis import RedisCommonQueueSubscriberControllerAdapterService
from mindor.core.controller.base import TaskState, TaskStatus
from mindor.core.controller.queue.codec import RedisStreamMeta
from mindor.core.controller.queue.drivers.redis import RedisControllerQueueService
from mindor.core.controller.queue.stream import RedisInboundStream
from mindor.core.foundation.variable.codec import StreamKind, VariableCodec
from mindor.core.workflow.interrupt import InterruptHandler, InterruptPoint
from mindor.core.workflow.workflow import Workflow
from mindor.dsl.schema.compose import ComposeConfig
from mindor.dsl.schema.controller import RedisControllerQueueConfig, RedisQueueSubscriberControllerAdapterConfig

redis = pytest.importorskip("redis")


@pytest.fixture
def redis_url() -> str:
    try:
        with socket.create_connection(("localhost", 6379), timeout=0.5):
            return "redis://localhost:6379"
    except OSError:
        pytest.skip("Redis is not reachable on localhost:6379")


@pytest.fixture
def queue_name() -> str:
    return f"test-known-defects-{ulid.ulid()}"


@pytest.fixture
async def dispatcher(redis_url, queue_name):
    service = RedisControllerQueueService(RedisControllerQueueConfig(driver="redis", name=queue_name))
    await service.start()
    yield service
    await service.stop()


async def _start_subscriber(controller: Any, queue_name: str) -> RedisCommonQueueSubscriberControllerAdapterService:
    config = RedisQueueSubscriberControllerAdapterConfig(type="queue-subscriber", driver="redis", name=queue_name)
    subscriber = RedisCommonQueueSubscriberControllerAdapterService(config, controller, daemon=True)
    await subscriber.start()

    return subscriber


@pytest.mark.anyio
@pytest.mark.xfail(strict=True, raises=AssertionError, reason="chunks carry `seq`, but the reader never compares it")
async def test_gap_in_a_trimmed_stream_is_detected():
    # What a reader sees after `max_stream_length` trimmed entries it had not read yet.
    entries = [
        { "event": "chunk", "kind": "text", "data": "one",  "seq": "1" },
        { "event": "chunk", "kind": "text", "data": "nine", "seq": "9" },
        { "event": "end" },
    ]

    class TrimmedRedis:
        async def xread(self, streams, count=None, block=None):
            return [ ("stream", [ (f"{len(entries)}-0", entries.pop(0)) ]) ]

    meta = RedisStreamMeta(stream_id="s", kind=StreamKind.TEXT, content_type=None, filename=None, size=None, attrs=None, stream_key="stream")
    error: Optional[Exception] = None

    try:
        async for _ in RedisInboundStream(client=TrimmedRedis(), meta=meta, codec=VariableCodec()):
            pass
    except Exception as e:
        error = e

    assert error is not None, "the reader finished normally although chunks 2-8 are missing"


@pytest.mark.anyio
@pytest.mark.xfail(strict=True, raises=AssertionError, reason="the runner waits for its own job ID, but the interrupt carries the remote one")
async def test_interrupt_raised_by_a_remote_workflow_is_flushed():
    compose = ComposeConfig.model_validate({
        "components": [ { "id": "remote", "type": "workflow", "action": { "workflow": "elsewhere" } } ],
        "workflows":  [ { "id": "wf", "jobs": [ { "id": "call-remote", "component": "remote" } ] } ],
    })
    flushed: List[InterruptPoint] = []

    async def _on_flush(points: List[InterruptPoint]) -> None:
        flushed.extend(points)

    async def _dispatch(workflow_id: str, input: Dict[str, Any], interrupt_handler: InterruptHandler) -> Any:
        # Same as CommonControllerQueueService.dispatch() on receiving "interrupted".
        future = asyncio.get_running_loop().create_future()
        return await interrupt_handler.interrupt(InterruptPoint(
            id="p", task_id="t", job_id="job-inside-elsewhere", run_id=None, phase="before", message=None, metadata=None, future=future,
        ))

    workflow = Workflow("wf", compose.workflows[0], ComponentGlobalConfigs(components=compose.components, workflows=compose.workflows))
    task = asyncio.create_task(workflow.run("t", {}, InterruptHandler(_on_flush), workflow_delegate=_dispatch))
    await asyncio.sleep(0.3)
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)

    assert [ point.id for point in flushed ] == [ "p" ]


@pytest.mark.anyio
@pytest.mark.xfail(strict=True, raises=RuntimeError, reason="INTERRUPTED counts as terminal for the subscriber, which reports the task as failed")
async def test_approval_on_a_worker_can_be_answered(dispatcher, queue_name, start_controller):
    controller = await start_controller({
        "components": [ { "id": "echo", "type": "shell", "action": { "command": [ "echo", "approved" ], "output": "${result.stdout}" } } ],
        "workflows":  [ { "id": "approve", "jobs": [ { "id": "j", "component": "echo", "interrupt": { "before": True } } ] } ],
    })
    subscriber = await _start_subscriber(controller, queue_name)
    handler = InterruptHandler()

    try:
        dispatched = asyncio.create_task(dispatcher.dispatch("task", "approve", {}, handler))

        for _ in range(50):
            await asyncio.sleep(0.1)

            if handler.points_for_task("task"):
                break

        handler.resolve("task", None)
        assert await asyncio.wait_for(dispatched, timeout=10) == "approved"
    finally:
        await subscriber.stop()


@pytest.mark.anyio
@pytest.mark.xfail(strict=True, raises=AssertionError, reason="the queue message has no field for them")
async def test_session_and_metadata_travel_with_the_task(redis_url, queue_name, start_controller):
    controller = await start_controller({
        "controller": { "runtime": "native", "adapters": [], "queue": { "driver": "redis", "name": queue_name } },
        "workflows":  [],
    })
    client = redis.asyncio.from_url(redis_url)

    try:
        await controller.run_workflow("remote", {}, wait_for_completion=False, session_id="session-1", metadata={ "user": "user-1" })
        _, message = await client.brpop([ f"{queue_name}:remote" ], timeout=5)
    finally:
        await client.aclose()

    assert "session-1" in message.decode() and "user-1" in message.decode()


@pytest.mark.anyio
@pytest.mark.xfail(strict=True, raises=asyncio.TimeoutError, reason="BRPOP removes the message before it is processed and nothing redelivers it")
async def test_task_survives_the_death_of_its_worker(dispatcher, queue_name):
    class Worker:
        """Stands in for a controller; the first instance never finishes."""

        workflow_schemas = { "wf": None }

        def __init__(self, hangs: bool):
            self.hangs = hangs
            self.received = asyncio.Event()

        async def run_workflow(self, workflow_id: str, input: Dict[str, Any], task_id: str, **kwargs: Any) -> TaskState:
            self.received.set()

            if self.hangs:
                await asyncio.Event().wait()

            return TaskState(task_id=task_id, status=TaskStatus.COMPLETED, workflow_id=workflow_id, output="done")

    dying, healthy = Worker(hangs=True), Worker(hangs=False)
    first = await _start_subscriber(dying, queue_name)
    dispatched = asyncio.create_task(dispatcher.dispatch("task", "wf", {}, InterruptHandler()))
    await asyncio.wait_for(dying.received.wait(), timeout=5)
    await first.stop()

    second = await _start_subscriber(healthy, queue_name)

    try:
        assert await asyncio.wait_for(dispatched, timeout=5) == "done"
    finally:
        await second.stop()
