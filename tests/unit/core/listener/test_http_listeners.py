"""Exercise actual HTTP listener routes without starting a server."""
import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from mindor.core.controller import ControllerService
from mindor.core.controller.base import TaskState, TaskStatus
from mindor.core.listener.services.http_callback import HttpCallbackListener
from mindor.core.listener.services.http_trigger import HttpTriggerListener
from mindor.dsl.schema.listener import HttpCallbackListenerConfig, HttpTriggerListenerConfig

pytest.importorskip("fastapi")
httpx = pytest.importorskip("httpx")
pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def post(listener, path, body):
    await listener._setup()
    # Returning a Response directly can mask unresolved return annotations.
    listener.app.openapi()
    transport = httpx.ASGITransport(app=listener.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.post(path, json=body)


async def test_telegram_trigger():
    config = HttpTriggerListenerConfig(
        type="http-trigger", path="/webhook", workflow="handle-message",
        input={"chat_id": "${body.message.chat.id}", "text": "${body.message.text}", "channel": "${query.channel}"},
    )
    listener = HttpTriggerListener("telegram", config, False)
    controller = AsyncMock(spec=ControllerService)
    controller.run_workflow.return_value = TaskState(task_id="task-1", status=TaskStatus.PENDING)
    body = {"message": {"chat": {"id": 42}, "text": "hello"}}

    with patch.object(ControllerService, "get_shared_instance", return_value=controller):
        response = await post(listener, "/webhook?channel=bot", body)

    assert response.status_code == 200
    controller.run_workflow.assert_awaited_once_with(
        "handle-message", {"chat_id": 42, "text": "hello", "channel": "bot"}, wait_for_completion=False
    )


@pytest.mark.parametrize("status", ["ok", "error"])
async def test_callback(monkeypatch, status):
    monkeypatch.setattr(HttpCallbackListener, "_pending_futures", {})
    config = HttpCallbackListenerConfig(
        type="http-callback", path="/callback", identify_by="${body.task_id}",
        result="${body.result}", status="${query.status}", success_when=["ok"], fail_when=["error"],
    )
    listener = HttpCallbackListener("callback", config, False)
    future = asyncio.get_running_loop().create_future()
    listener.register_pending_future("a", future)

    response = await post(listener, f"/callback?status={status}", {"task_id": "a", "result": "done"})

    assert response.status_code == 200
    if status == "error":
        with pytest.raises(RuntimeError, match="Task failed"):
            future.result()
    else:
        assert future.result() == "done"
