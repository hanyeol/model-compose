"""Known defects: state that leaks between components, runs or tasks."""

from __future__ import annotations

import os
from typing import Any, Dict

import pytest

from mindor.core.utils import caching


@pytest.mark.anyio
@pytest.mark.xfail(strict=True, raises=AssertionError, reason="inline components are started without setup(), which is what creates the runtime manager")
async def test_inline_component_honours_its_runtime(start_controller):
    controller = await start_controller({
        "workflows": [ { "id": "wf", "jobs": [ { "id": "a", "component": {
            "type":    "shell",
            "driver":  "local",
            "runtime": "process",
            "action":  { "command": [ "sh", "-c", "echo $PPID" ], "output": "${result.stdout}" },
        } } ] } ],
    })
    state = await controller.run_workflow("wf", {})

    assert state.error is None
    assert int(state.output) != os.getpid()


@pytest.mark.anyio
@pytest.mark.xfail(strict=True, raises=AssertionError, reason="with several terminal jobs the last one to finish overwrites the output")
async def test_output_does_not_depend_on_which_job_finishes_last(start_controller):
    def _job(name: str) -> Dict[str, Any]:
        return { "id": name, "component": "worker", "input": { "delay": f"${{input.{name}}}" }, "output": name }

    controller = await start_controller({
        "components": [ { "id": "worker", "type": "shell", "action": { "command": [ "sleep", "${input.delay}" ] } } ],
        "workflows":  [ { "id": "wf", "jobs": [ _job("a"), _job("b") ] } ],
    })
    first  = await controller.run_workflow("wf", { "a": "0", "b": "0.3" })
    second = await controller.run_workflow("wf", { "a": "0.3", "b": "0" })

    assert first.output == second.output


@pytest.mark.anyio
@pytest.mark.xfail(strict=True, raises=AssertionError, reason="ExpiringDict.cleanup() has no caller; an entry only goes away when it is looked up again")
async def test_expired_task_results_are_released(start_controller, monkeypatch):
    controller = await start_controller({
        "components": [ { "id": "echo", "type": "shell", "action": { "command": [ "echo", "hi" ] } } ],
        "workflows":  [ { "id": "wf", "jobs": [ { "id": "a", "component": "echo" } ] } ],
    })
    expired = await controller.run_workflow("wf", {})

    now = caching.time.time
    monkeypatch.setattr(caching.time, "time", lambda: now() + 2 * 3600) # results are kept for one hour
    await controller.run_workflow("wf", {})

    assert expired.task_id not in controller.task_states._store
