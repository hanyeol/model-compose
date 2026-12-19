"""Exercise HTTP listener routes without starting a server."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, call, patch

import pytest

from mindor.core.controller import ControllerService
from mindor.core.listener.services.http_callback import HttpCallbackListener
from mindor.core.listener.services.http_trigger import HttpTriggerListener
from mindor.dsl.schema.listener import HttpCallbackListenerConfig, HttpTriggerListenerConfig

pytest.importorskip("fastapi")
httpx = pytest.importorskip("httpx")
pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


def trigger_listener(bulk=False):
    config = HttpTriggerListenerConfig(
        type="http-trigger", path="/webhook", bulk=bulk, workflow="handle-message",
        input={
            "chat_id": "${body.message.chat.id}",
            "text": "${body.message.text}",
            "from": "${body.message.from.first_name}",
            "channel": "${query.channel}",
        },
    )
    return HttpTriggerListener("telegram", config, False)


def callback_listener(bulk=False):
    config = HttpCallbackListenerConfig(
        type="http-callback", path="/callback", bulk=bulk,
        identify_by="${body.task_id}", result="${body.result.value}",
        status="${query.status}", success_when=["ok"], fail_when=["error"],
    )
    return HttpCallbackListener("callback", config, False)


@pytest.mark.parametrize("factory", [trigger_listener, callback_listener])
async def test_request_is_injected(factory):
    listener = factory()
    await listener._setup()
    route = listener.router.routes[0]
    assert route.dependant.request_param_name == "request"
    assert not route.dependant.query_params


async def post(listener, path, body):
    await listener._setup()
    transport = httpx.ASGITransport(app=listener.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.post(path, json=body)


@pytest.mark.parametrize("bulk", [False, True])
async def test_telegram_trigger(bulk):
    texts = ["hello", "bye"] if bulk else ["hello"]
    updates = [
        {"message": {"chat": {"id": 42}, "text": text, "from": {"first_name": "Sam"}}}
        for text in texts
    ]
    states = [{"task_id": text, "status": "pending"} for text in texts]
    controller = AsyncMock()
    controller.run_workflow.side_effect = [
        SimpleNamespace(**state, output=None, error=None) for state in states
    ]
    with patch.object(ControllerService, "get_shared_instance", return_value=controller):
        response = await post(trigger_listener(bulk), "/webhook?channel=bot", updates if bulk else updates[0])

    assert response.status_code == 200
    assert response.json() == (states if bulk else states[0])
    assert controller.run_workflow.await_args_list == [
        call("handle-message", {"chat_id": 42, "text": text, "from": "Sam", "channel": "bot"},
             wait_for_completion=False)
        for text in texts
    ]


async def test_trigger_failure():
    controller = AsyncMock()
    controller.run_workflow.side_effect = RuntimeError("offline")
    body = {"message": {"chat": {"id": 42}, "text": "hello", "from": {"first_name": "Sam"}}}
    with patch.object(ControllerService, "get_shared_instance", return_value=controller):
        response = await post(trigger_listener(), "/webhook?channel=bot", body)

    assert response.status_code == 500
    assert response.json() == {"detail": "Failed to trigger workflow: offline"}


@pytest.mark.parametrize("bulk,status", [(False, "ok"), (False, "error"), (True, "ok")])
async def test_callback(monkeypatch, bulk, status):
    monkeypatch.setattr(HttpCallbackListener, "_pending_futures", {})
    listener = callback_listener(bulk)
    ids = ["a", "b"] if bulk else ["a"]
    futures = {key: asyncio.get_running_loop().create_future() for key in ids}
    for key, future in futures.items():
        listener.register_pending_future(key, future)

    items = [{"task_id": key, "result": {"value": key.upper()}} for key in ids]
    response = await post(listener, f"/callback?status={status}", items if bulk else items[0])

    assert response.status_code == 200
    assert response.content == b""
    assert not listener._pending_futures
    for key, future in futures.items():
        if status == "error":
            with pytest.raises(RuntimeError, match=f"Task failed for '{key}'"):
                future.result()
        else:
            assert future.result() == key.upper()
