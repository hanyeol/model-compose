"""`retry` and `on_error` for jobs whose output is a stream.

A stream that fails before its first chunk has not shown anything to anyone, so it
is still a failure of the job. After that the consumer has part of the output and
the error belongs to the stream.
"""

from __future__ import annotations

from typing import Any, Dict, List

import pytest

from mindor.core.component.component import ComponentInstances
from mindor.core.controller.base import TaskStatus


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_component_instances():
    ComponentInstances.clear()
    yield
    ComponentInstances.clear()


def _flaky(first: str, later: str, marker, streaming: bool = True, **action: Any) -> Dict[str, Any]:
    """Runs `first` on the first attempt and `later` from then on."""
    script = f'if [ -e "$0" ]; then {later}; else touch "$0"; {first}; fi'
    return { "id": "flaky", "type": "shell", "action": { "command": [ "sh", "-c", script, str(marker) ], "streaming": streaming, **action } }


async def _start(start_controller, component: Dict[str, Any], **job: Any):
    return await start_controller({
        "components": [ component ],
        "workflows":  [ { "id": "wf", "jobs": [ { "id": "j", "component": component["id"], **job } ] } ],
    })


@pytest.mark.anyio
@pytest.mark.parametrize("output, chunks", [
    ("${output}",                [ "a\n", "b\n" ]),
    ("${output as stream/json}", [ '"a\\n"', '"b\\n"' ]),
], ids=[ "plain", "encoded" ])
async def test_failure_before_the_first_chunk_is_retried(start_controller, tmp_path, output, chunks):
    controller = await _start(start_controller, _flaky("exit 1", "echo a; echo b", tmp_path / "marker"), retry=2, output=output)
    state = await controller.run_workflow("wf", {}, stop_at_streaming=True)

    assert [ chunk async for chunk in state.output ] == chunks


@pytest.mark.anyio
async def test_failure_after_the_first_chunk_is_not_retried(start_controller, tmp_path):
    controller = await _start(start_controller, _flaky("echo part; sleep 0.1; exit 1", "echo again", tmp_path / "marker"), retry=2)
    state = await controller.run_workflow("wf", {}, stop_at_streaming=True)
    chunks: List[str] = []

    with pytest.raises(RuntimeError):
        async for chunk in state.output:
            chunks.append(chunk)

    assert chunks == [ "part\n" ]


@pytest.mark.anyio
async def test_on_error_replaces_a_stream_that_never_started(start_controller, tmp_path):
    controller = await _start(start_controller, _flaky("exit 1", "echo a", tmp_path / "marker"), on_error={ "output": "fallback" })
    state = await controller.run_workflow("wf", {}, stop_at_streaming=True)

    assert (state.status, state.output) == (TaskStatus.COMPLETED, "fallback")


@pytest.mark.anyio
async def test_empty_stream_is_not_a_failure(start_controller, tmp_path):
    controller = await _start(start_controller, _flaky("true", "echo again", tmp_path / "marker"), retry=2)
    state = await controller.run_workflow("wf", {}, stop_at_streaming=True)

    assert [ chunk async for chunk in state.output ] == []


@pytest.mark.anyio
@pytest.mark.parametrize("streaming", [ False, True ], ids=[ "plain-output", "streaming-output" ])
async def test_job_that_already_read_a_stream_is_not_retried(start_controller, tmp_path, streaming):
    # The second attempt would find the input stream empty and report success for it.
    collect = "async def hook(input, **_):\n    return ''.join([ chunk async for chunk in input ])"
    controller = await start_controller({
        "components": [
            { "id": "gen", "type": "shell", "action": { "command": [ "echo", "hi" ], "streaming": True } },
            _flaky("exit 1", "echo ok", tmp_path / "marker", streaming=streaming),
        ],
        "workflows": [ { "id": "wf", "jobs": [
            { "id": "source", "component": "gen" },
            { "id": "j", "component": "flaky", "input": "${jobs.source.output}", "hook": { "before": [ { "script": collect } ] }, "depends_on": [ "source" ], "retry": 2 },
        ] } ],
    })
    state = await controller.run_workflow("wf", {}, stop_at_streaming=True)

    assert state.status == TaskStatus.FAILED
    assert "exit code 1" in state.error
