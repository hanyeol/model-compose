"""`max_concurrent_count` covers a streaming action until its stream ends.

The action returns as soon as its stream is available, while the model or process
behind it is still producing. The slot must outlive the call, without ever leaving
a workflow waiting for a slot that only its own progress could free.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict

import pytest

from mindor.core.component import streaming
from mindor.core.component.component import ComponentInstances

# `mkdir` is atomic: a run that finds the directory already there overlapped another run.
EXCLUSIVE_SCRIPT = 'mkdir "$0" 2>/dev/null && echo alone || echo overlap; sleep 0.2; rmdir "$0" 2>/dev/null || true'

FAR_IN_THE_FUTURE = 60.0


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_component_instances():
    ComponentInstances.clear()
    yield
    ComponentInstances.clear()


@pytest.fixture(autouse=True)
def no_idle_release(monkeypatch):
    # So that only the tests about idle streams can pass because of it.
    monkeypatch.setattr(streaming, "_STREAM_IDLE_TIMEOUT", FAR_IN_THE_FUTURE)


def _streaming_component(id: str, *command: str, **fields: Any) -> Dict[str, Any]:
    return { "id": id, "type": "shell", "max_concurrent_count": 1, "action": { "command": list(command), "streaming": True }, **fields }


def _two_way_component(id: str, **fields: Any) -> Dict[str, Any]:
    return { "id": id, "type": "shell", "max_concurrent_count": 1, "actions": [
        { "id": "produce", "command": [ "sh", "-c", "echo 1; sleep 0.1; echo 2" ], "streaming": True },
        { "id": "consume", "command": [ "echo", f"{id}:${{input}}" ], "output": "${result.stdout}" },
    ], **fields }


def _process_stream_workflow(id: str, producer: str, consumer: str) -> Dict[str, Any]:
    return { "id": id, "jobs": [
        { "id": "stream", "component": producer, "action": "produce" },
        { "id": "each", "type": "for-each", "input": "${jobs.stream.output}", "depends_on": [ "stream" ],
          "do": { "type": "component", "component": consumer, "action": "consume", "input": "${item}" } },
    ] }


async def _run(controller, workflow_id: str = "wf") -> Any:
    state = await controller.run_workflow(workflow_id, {}, stop_at_streaming=True)

    if hasattr(state.output, "__aiter__"):
        return [ chunk.strip() async for chunk in state.output ]

    assert state.error is None
    return state.output


@pytest.mark.anyio
@pytest.mark.parametrize("runtime", [ "embedded", "process" ])
async def test_streaming_actions_do_not_overlap(start_controller, tmp_path, runtime):
    controller = await start_controller({
        "components": [ _streaming_component("gen", "sh", "-c", EXCLUSIVE_SCRIPT, str(tmp_path / "lock"), runtime=runtime) ],
        "workflows":  [ { "id": "wf", "jobs": [ { "id": "j", "component": "gen" } ] } ],
    })
    await _run(controller) # Starts the worker

    results = await asyncio.wait_for(asyncio.gather(*[ _run(controller) for _ in range(3) ]), timeout=20)

    assert results == [ [ "alone" ] ] * 3


@pytest.mark.anyio
@pytest.mark.parametrize("runtime", [ "embedded", "process" ])
async def test_component_can_process_its_own_stream(start_controller, runtime):
    controller = await start_controller({
        "components": [ _two_way_component("x", runtime=runtime) ],
        "workflows":  [ _process_stream_workflow("wf", producer="x", consumer="x") ],
    })

    assert await asyncio.wait_for(_run(controller), timeout=20) == [ "x:1", "x:2" ]


@pytest.mark.anyio
async def test_for_each_batch_can_exceed_the_limit_with_streams_it_has_not_read_yet(start_controller):
    controller = await start_controller({
        "components": [ _streaming_component("echo", "echo", "${input}") ],
        "workflows":  [ { "id": "wf", "jobs": [
            { "id": "each", "type": "for-each", "input": [ "1", "2", "3" ], "batch_size": 3, "do": { "type": "component", "component": "echo", "input": "${item}" } },
        ] } ],
    })

    assert await asyncio.wait_for(_run(controller), timeout=10) == [ "1\n", "2\n", "3\n" ]


@pytest.mark.anyio
@pytest.mark.parametrize("how", [ "closed", "stopped-early", "cancelled" ])
async def test_slot_is_free_after_a_stream_is_dropped(start_controller, how):
    controller = await start_controller({
        "components": [ _streaming_component("gen", "printf", "a\\nb\\n") ],
        "workflows":  [ { "id": "wf", "jobs": [ { "id": "j", "component": "gen" } ] } ],
    })
    state = await controller.run_workflow("wf", {}, stop_at_streaming=True)

    if how == "stopped-early":
        await anext(aiter(state.output))

    if how == "cancelled":
        await controller.cancel_workflow(state.task_id)
    else:
        await state.output.aclose()

    assert await asyncio.wait_for(_run(controller), timeout=5) == [ "a", "b" ]


@pytest.mark.anyio
async def test_stream_nobody_reads_gives_up_its_slot(start_controller, monkeypatch):
    monkeypatch.setattr(streaming, "_STREAM_IDLE_TIMEOUT", 0.2)
    controller = await start_controller({
        "components": [ _streaming_component("gen", "echo", "hi") ],
        "workflows":  [ { "id": "wf", "jobs": [ { "id": "j", "component": "gen" } ] } ],
    })
    abandoned = await controller.run_workflow("wf", {}, stop_at_streaming=True)

    assert await asyncio.wait_for(_run(controller), timeout=5) == [ "hi" ]

    # Still readable, it only stopped counting towards the limit.
    assert [ chunk async for chunk in abandoned.output ] == [ "hi\n" ]


@pytest.mark.anyio
async def test_workflows_waiting_for_each_other_recover(start_controller, monkeypatch):
    # Each one reads a stream of the component that the other one wants to run.
    monkeypatch.setattr(streaming, "_STREAM_IDLE_TIMEOUT", 0.2)
    controller = await start_controller({
        "components": [ _two_way_component("x"), _two_way_component("y") ],
        "workflows":  [ _process_stream_workflow("xy", producer="x", consumer="y"), _process_stream_workflow("yx", producer="y", consumer="x") ],
    })
    results = await asyncio.wait_for(asyncio.gather(_run(controller, "xy"), _run(controller, "yx")), timeout=10)

    assert results == [ [ "y:1", "y:2" ], [ "x:1", "x:2" ] ]
