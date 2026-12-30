"""Known defects: mistakes and failures that pass without anyone being told."""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List

import pytest
from click.testing import CliRunner
from pydantic import ValidationError

from mindor.cli.compose import compose_command
from mindor.core.compose import validate_compose_config
from mindor.core.compose.manager import ComposeManager
from mindor.core.controller.base import JobEvent
from mindor.core.tracer import tracing
from mindor.dsl.schema.compose import ComposeConfig

ECHO    = { "id": "echo", "type": "shell", "action": { "command": [ "echo", "hi" ] } }
FAILING = { "id": "failing", "type": "shell", "action": { "command": [ "sh", "-c", "exit 1" ] } }


@pytest.mark.xfail(strict=True, raises=pytest.fail.Exception, reason="schemas use pydantic's default extra='ignore'")
@pytest.mark.parametrize("workflow_job, component", [
    ({ "id": "b", "component": "echo", "depend_on": [ "a" ] }, ECHO),
    ({ "id": "b", "component": "echo" }, { **ECHO, "max_concurent_count": 1 }),
], ids=[ "job", "component" ])
def test_misspelled_key_is_rejected(workflow_job, component):
    with pytest.raises(ValidationError):
        ComposeConfig.model_validate({
            "components": [ component ],
            "workflows":  [ { "id": "wf", "jobs": [ { "id": "a", "component": "echo" }, workflow_job ] } ],
        })


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="`${jobs.*}` references are not checked and resolve to an empty value")
def test_reference_to_unknown_job_is_reported_by_validate():
    compose = ComposeConfig.model_validate({
        "components": [ ECHO ],
        "workflows":  [ { "id": "wf", "jobs": [ { "id": "a", "component": "echo", "input": { "text": "${jobs.typo.output}" } } ] } ],
    })

    assert validate_compose_config(compose) != []


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="only the `validate` command runs ComposeValidator")
def test_up_refuses_a_configuration_that_validate_rejects(tmp_path, monkeypatch):
    launched: List[bool] = []

    async def _launch_services(self, detach: bool, verbose: bool) -> None:
        launched.append(True)

    monkeypatch.setattr(ComposeManager, "launch_services", _launch_services)
    config = tmp_path / "model-compose.yml"
    config.write_text("workflow: { id: wf, jobs: [ { id: a, component: missing } ] }\n")

    assert CliRunner().invoke(compose_command, [ "-f", str(config), "validate" ]).exit_code == 1

    result = CliRunner().invoke(compose_command, [ "-f", str(config), "up" ])
    assert (result.exit_code, launched) == (1, [])


@pytest.mark.anyio
@pytest.mark.xfail(strict=True, raises=AssertionError, reason="on_error turns the failure into a plain `completed` event")
async def test_error_absorbed_by_on_error_is_visible_in_job_events(start_controller):
    controller = await start_controller({
        "components": [ FAILING ],
        "workflows":  [ { "id": "wf", "jobs": [ { "id": "a", "component": "failing", "on_error": "ignore" } ] } ],
    })
    events: List[JobEvent] = []

    async def _on_event(event: Any) -> None:
        if isinstance(event, JobEvent):
            events.append(event)

    await controller.run_workflow("wf", {}, on_event=_on_event)

    assert any(event.error for event in events)


@pytest.mark.anyio
@pytest.mark.xfail(strict=True, raises=AssertionError, reason="tracing.on_job_error is defined but never called, and cancellation reports nothing")
@pytest.mark.parametrize("outcome", [ "failed", "cancelled" ])
async def test_every_traced_job_is_closed(start_controller, monkeypatch, outcome):
    # A span that is never ended is never exported: the failed job is missing from the trace.
    calls: Dict[str, int] = {}

    for name in ("on_job_start", "on_job_end", "on_job_error"):
        monkeypatch.setattr(tracing, name, lambda *args, _name=name, **kwargs: calls.__setitem__(_name, calls.get(_name, 0) + 1))

    controller = await start_controller({
        "components": [ FAILING, { "id": "slow", "type": "shell", "action": { "command": [ "sleep", "30" ] } } ],
        "workflows":  [
            { "id": "failed",    "jobs": [ { "id": "a", "component": "failing" } ] },
            { "id": "cancelled", "jobs": [ { "id": "a", "component": "slow" } ] },
        ],
    })
    state = await controller.run_workflow(outcome, {}, wait_for_completion=(outcome == "failed"))

    if outcome == "cancelled":
        await asyncio.sleep(0.3)
        await controller.cancel_workflow(state.task_id)

    assert calls["on_job_start"] == 1
    assert calls.get("on_job_end", 0) + calls.get("on_job_error", 0) == 1
