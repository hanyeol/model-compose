"""When one job fails, work running next to it must stop with the workflow.

A sibling that keeps running after the task was reported `failed` still writes
files, calls paid APIs and holds the GPU, and with a job-level `retry` it even
overlaps the next attempt.

Covers:
- parallel jobs in a workflow
- items of one `for-each` batch
- runs of one `repeat_count` job
- the terminal event each interrupted job reports
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Dict, List

import pytest

from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.component import ComponentInstances
from mindor.core.workflow.interrupt import InterruptHandler
from mindor.core.workflow.workflow import Workflow
from mindor.dsl.schema.compose import ComposeConfig

SIBLING_DURATION = 0.6


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_component_instances():
    ComponentInstances.clear()
    yield
    ComponentInstances.clear()


# Sleeps, records that it got to the end, then exits with the requested code.
WORKER_COMPONENT = {
    "id":   "worker",
    "type": "shell",
    "action": {
        "command": [ "sh", "-c", 'sleep "$1"; echo "$2" >> "$0"; exit "$3"', "${input.log}", "${input.duration}", "${input.name}", "${input.exit_code}" ],
    },
}


def _worker_input(log: Path, name: str, duration: float, exit_code: int = 0) -> Dict[str, Any]:
    return { "log": str(log), "name": name, "duration": str(duration), "exit_code": str(exit_code) }


async def _run_and_settle(jobs: List[Dict[str, Any]], input: Any = None) -> List[Dict[str, Any]]:
    """Run a workflow that is expected to fail, then outlast any orphaned sibling."""
    compose = ComposeConfig.model_validate({
        "components": [ WORKER_COMPONENT ],
        "workflows":  [ { "id": "wf", "jobs": jobs } ],
    })
    events: List[Dict[str, Any]] = []

    async def _on_job_event(event: Dict[str, Any]) -> None:
        events.append(event)

    workflow = Workflow("wf", compose.workflows[0], ComponentGlobalConfigs(components=compose.components, workflows=compose.workflows))

    with pytest.raises(RuntimeError, match="exit code 1"):
        await workflow.run("test-task", input or {}, InterruptHandler(), on_job_event=_on_job_event)

    await asyncio.sleep(SIBLING_DURATION + 0.4)

    return events


def _completed_names(log: Path) -> List[str]:
    return log.read_text().split() if log.exists() else []


def _terminal_events(events: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    outcomes: Dict[str, List[str]] = {}

    for event in events:
        if event["event"] != "started":
            outcomes.setdefault(event["job_id"], []).append(event["event"])

    return outcomes


class TestParallelJobs:
    @pytest.mark.anyio
    async def test_running_sibling_is_cancelled(self, tmp_path):
        log = tmp_path / "log"
        events = await _run_and_settle([
            { "id": "bad",     "component": "worker", "input": _worker_input(log, "bad", 0.1, exit_code=1) },
            { "id": "sibling", "component": "worker", "input": _worker_input(log, "sibling", SIBLING_DURATION) },
        ])

        assert _completed_names(log) == [ "bad" ]
        assert _terminal_events(events) == { "bad": [ "failed" ], "sibling": [ "cancelled" ] }

    @pytest.mark.anyio
    async def test_every_started_job_reports_exactly_one_outcome(self, tmp_path):
        # Jobs finishing around the same moment race the failure; whichever way
        # the race goes, none of them may be left without a terminal event.
        log = tmp_path / "log"
        events = await _run_and_settle([
            { "id": "bad", "component": "worker", "input": _worker_input(log, "bad", 0.1, exit_code=1) },
            *[
                { "id": f"peer-{index}", "component": "worker", "input": _worker_input(log, f"peer-{index}", 0.1) }
                for index in range(5)
            ],
        ])

        started = { event["job_id"] for event in events if event["event"] == "started" }
        outcomes = _terminal_events(events)

        assert set(outcomes) == started
        assert all(len(outcome) == 1 for outcome in outcomes.values())


class TestInlineItems:
    @pytest.mark.anyio
    async def test_for_each_batch_peers_are_cancelled(self, tmp_path):
        log = tmp_path / "log"
        await _run_and_settle([ {
            "id":         "items",
            "type":       "for-each",
            "input":      "${input.items}",
            "batch_size": 2,
            "do":         { "component": "worker", "input": "${item}" },
        } ], input={
            "items": [ _worker_input(log, "peer", SIBLING_DURATION), _worker_input(log, "bad", 0.1, exit_code=1) ],
        })

        assert _completed_names(log) == [ "bad" ]

    @pytest.mark.anyio
    async def test_retry_does_not_overlap_the_previous_attempt(self, tmp_path):
        log = tmp_path / "log"
        await _run_and_settle([ {
            "id":         "items",
            "type":       "for-each",
            "input":      "${input.items}",
            "batch_size": 2,
            "retry":      2,
            "do":         { "component": "worker", "input": "${item}" },
        } ], input={
            "items": [ _worker_input(log, "peer", SIBLING_DURATION), _worker_input(log, "bad", 0.1, exit_code=1) ],
        })

        assert _completed_names(log) == [ "bad", "bad" ]

    @pytest.mark.anyio
    async def test_repeat_count_peers_are_cancelled(self, tmp_path):
        # The first run to take the lock directory fails at once; the other sleeps.
        log, lock = tmp_path / "log", tmp_path / "lock"
        await _run_and_settle([ {
            "id":           "repeated",
            "repeat_count": 2,
            "component":    {
                "type":   "shell",
                "driver": "local",
                "action": { "command": [
                    "sh", "-c", f'if mkdir "$1" 2>/dev/null; then sleep 0.1; exit 1; fi; sleep {SIBLING_DURATION}; echo peer >> "$0"', str(log), str(lock),
                ] },
            },
        } ])

        assert _completed_names(log) == []
