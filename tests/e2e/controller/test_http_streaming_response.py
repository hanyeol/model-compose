"""HTTP requests for a workflow that turns out to stream its output."""

from __future__ import annotations

import pytest

from mindor.core.component.component import ComponentInstances
from mindor.core.controller.adapters.services.http_server import HttpServerControllerAdapterService
from mindor.core.controller.base import TaskStatus
from mindor.dsl.schema.controller import HttpServerControllerAdapterConfig

httpx = pytest.importorskip("httpx")


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_component_instances():
    ComponentInstances.clear()
    yield
    ComponentInstances.clear()


@pytest.mark.anyio
async def test_rejected_request_leaves_no_task_behind(start_controller):
    # Nobody holds the stream, so the task could never finish and would occupy its
    # controller and component slots for good.
    controller = await start_controller({
        "components": [ { "id": "gen", "type": "shell", "max_concurrent_count": 1, "action": { "command": [ "echo", "hi" ], "streaming": True } } ],
        "workflows":  [ { "id": "wf", "jobs": [ { "id": "j", "component": "gen" } ] } ],
    })
    adapter = HttpServerControllerAdapterService(HttpServerControllerAdapterConfig(type="http-server", websocket=False), controller, daemon=False)
    await adapter._setup()

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=adapter.app), base_url="http://test") as client:
        rejected = await client.post("/workflows/runs", json={ "workflow_id": "wf" })
        accepted = await client.post("/workflows/runs", json={ "workflow_id": "wf", "output_only": True }, timeout=5)

    assert rejected.status_code == 400
    assert (accepted.status_code, accepted.text) == (200, "hi\n")
    assert sorted(controller.get_task_state(task_id).status for task_id in controller.task_states.keys()) == [ TaskStatus.CANCELLED, TaskStatus.COMPLETED ]
