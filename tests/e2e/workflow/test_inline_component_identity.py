"""Inline components must never be confused with one another.

Component instances live in a process-wide cache. Job IDs are only unique within a
workflow, so keying inline components by job ID alone made a second workflow
silently run the first one's component and report `completed` with its output.
"""

from __future__ import annotations

from typing import Any, Dict, List

import pytest

from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.component import ComponentInstances
from mindor.core.workflow.interrupt import InterruptHandler
from mindor.core.workflow.workflow import Workflow
from mindor.dsl.schema.compose import ComposeConfig


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_component_instances():
    ComponentInstances.clear()
    yield
    ComponentInstances.clear()


def _echo(text: str, **fields: Any) -> Dict[str, Any]:
    return { "type": "shell", "driver": "local", "action": { "command": [ "echo", text ], "output": "${result.stdout}" }, **fields }


async def _run(compose: ComposeConfig, workflow_id: str) -> Any:
    config = next(workflow for workflow in compose.workflows if workflow.id == workflow_id)
    global_configs = ComponentGlobalConfigs(components=compose.components, workflows=compose.workflows)

    return await Workflow(workflow_id, config, global_configs).run("test-task", {}, InterruptHandler())


def _compose(workflows: List[Dict[str, Any]], components: List[Dict[str, Any]] = None) -> ComposeConfig:
    return ComposeConfig.model_validate({ "components": components or [], "workflows": workflows })


class TestInlineComponentIdentity:
    @pytest.mark.anyio
    async def test_same_job_id_in_two_workflows(self):
        compose = _compose([
            { "id": "first",  "jobs": [ { "id": "run", "component": _echo("from first") } ] },
            { "id": "second", "jobs": [ { "id": "run", "component": _echo("from second") } ] },
        ])

        assert await _run(compose, "first") == "from first"
        assert await _run(compose, "second") == "from second"

    @pytest.mark.anyio
    async def test_default_job_id_in_two_workflows(self):
        compose = _compose([
            { "id": "first",  "job": { "component": _echo("from first") } },
            { "id": "second", "job": { "component": _echo("from second") } },
        ])

        assert await _run(compose, "first") == "from first"
        assert await _run(compose, "second") == "from second"

    @pytest.mark.anyio
    async def test_nested_inline_jobs_in_two_workflows(self):
        def _for_each(text: str) -> Dict[str, Any]:
            return { "id": "items", "type": "for-each", "input": [ 1 ], "do": { "component": _echo(text) } }

        compose = _compose([
            { "id": "first",  "jobs": [ _for_each("from first") ] },
            { "id": "second", "jobs": [ _for_each("from second") ] },
        ])

        assert await _run(compose, "first") == [ "from first" ]
        assert await _run(compose, "second") == [ "from second" ]

    @pytest.mark.anyio
    async def test_job_id_equal_to_a_declared_component_id(self):
        compose = _compose(
            [
                { "id": "declared", "jobs": [ { "id": "job",  "component": "echo" } ] },
                { "id": "inline",   "jobs": [ { "id": "echo", "component": _echo("inline") } ] },
            ],
            components=[ _echo("declared", id="echo") ],
        )

        assert await _run(compose, "declared") == "declared"
        assert await _run(compose, "inline") == "inline"

    @pytest.mark.anyio
    async def test_instance_is_still_reused_across_runs(self):
        # The cache exists so a model declared inline is loaded once, not per run.
        compose = _compose([ { "id": "wf", "jobs": [ { "id": "run", "component": _echo("hello") } ] } ])

        await _run(compose, "wf")
        instances = dict(ComponentInstances)
        await _run(compose, "wf")

        assert len(instances) == 1
        assert ComponentInstances == instances
