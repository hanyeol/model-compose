"""Drive the voip-trigger listener and voip-channel component over a real WebSocket,
with a stand-in for Asterisk's chan_websocket on the other end."""
import asyncio, base64, json, re
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("numpy")
websockets = pytest.importorskip("websockets")

from mindor.core.foundation.voip.backends.asterisk.manager import async_timeout
from pydantic import TypeAdapter, ValidationError
from mindor.core.component.component import create_component
from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.controller import ControllerService
from mindor.core.controller.base import TaskState, TaskStatus
from mindor.core.foundation.streaming.audio import PcmStreamResource
from mindor.core.foundation.streaming.resources import AsyncIterableStreamResource
from mindor.core.listener.services.voip_trigger import VoipTriggerListener
from mindor.dsl.schema.component import ComponentConfig
from mindor.dsl.schema.listener import VoipTriggerListenerConfig

pytestmark = pytest.mark.anyio

FRAME = 640  # 20 ms of slin16


@pytest.fixture
def anyio_backend():
    return "asyncio"


def phone_config(**extra):
    return TypeAdapter(ComponentConfig).validate_python({
        "id": "phone", "type": "voip-channel", "driver": "asterisk",
        "manager": {"port": 15038, "username": "mc", "password": "pw"}, **extra,
        "actions": [
            {"id": "dial", "method": "dial", "to": "${input.to}", "caller_id": "${input.caller_id}", "timeout": "5s"},
            {"id": "answer", "method": "answer", "call": "${input.call}"},
            {"id": "listen", "method": "receive", "call": "${input.call}"},
            {"id": "speak", "method": "send", "call": "${input.call}", "audio": "${input.audio}"},
            {"id": "flush", "method": "flush", "call": "${input.call}"},
            {"id": "hangup", "method": "hangup", "call": "${input.call}"},
        ],
    })


phone = create_component("phone", phone_config(), ComponentGlobalConfigs(), None, daemon=False, cache=False)


def act(action, call_id, **input):
    return phone.run(action, "run", {"call": call_id, **input})


class FakeAsterisk:
    def __init__(self, ws):
        self.ws, self.audio, self.commands = ws, bytearray(), []
        self.auto_mark = True

    async def start(self, format="slin16"):
        await self.ws.send(json.dumps({"event": "MEDIA_START", "connection_id": "mc", "channel_id": "c.1",
                                       "format": format, "optimal_frame_size": FRAME, "ptime": 20}))
        self.task = asyncio.create_task(self._read())

    async def _read(self):
        async for message in self.ws:
            if isinstance(message, bytes):
                assert len(message) % FRAME == 0  # chan_websocket silently drops partial frames
                self.audio.extend(message)
                continue
            command = json.loads(message)
            self.commands.append(command["command"])
            if command["command"] == "MARK_MEDIA" and self.auto_mark:
                await self.ws.send(json.dumps({"event": "MEDIA_MARK_PROCESSED", "correlation_id": command["correlation_id"]}))
            if command["command"] == "HANGUP":
                await self.ws.close()

    async def until(self, predicate):
        async with async_timeout(3):
            while not predicate():
                await asyncio.sleep(0.01)


@asynccontextmanager
async def serving(handler, **extra):
    """Run a listener whose calls are handled by `handler(input)`."""
    config = VoipTriggerListenerConfig(type="voip-trigger", port=18092, path="/calls", **{"workflow": "wf", **extra})
    listener = VoipTriggerListener("voip", config, True)
    controller = AsyncMock(spec=ControllerService)

    async def run(workflow_id, input):
        await handler(input)
        return TaskState(task_id="t", status=TaskStatus.COMPLETED)

    controller.run_workflow.side_effect = run
    with patch.object(ControllerService, "get_shared_instance", return_value=controller):
        await listener.start()
        while listener.server is None:
            await asyncio.sleep(0.01)
        try:
            yield listener
        finally:
            await listener.stop()


def dial(query="?caller=101&callee=700", path="/calls", **kw):
    return websockets.connect(f"ws://127.0.0.1:18092{path}{query}", subprotocols=["media"], **kw)


def silence(seconds, sample_rate=16000):
    return PcmStreamResource(b"\1\0" * int(seconds * sample_rate), {"sample_rate": sample_rate, "channels": 1, "bit_depth": 16})


async def test_echo_call():
    seen = {}

    async def echo(input):
        seen.update(input)
        audio = await act("listen", input["call_id"])
        seen["result"] = await act("speak", input["call_id"], audio=audio)

    async with serving(echo):
        async with dial() as ws:
            pbx = FakeAsterisk(ws)
            await pbx.start()
            await pbx.until(lambda: pbx.commands == ["ANSWER"])
            await asyncio.sleep(0.05)
            sent = b"".join(bytes([n, 0]) * (FRAME // 2) for n in range(1, 11))
            for offset in range(0, len(sent), FRAME):
                await ws.send(sent[offset:offset + FRAME])
            await pbx.until(lambda: len(pbx.audio) == len(sent))
            assert bytes(pbx.audio) == sent
        async with async_timeout(3):
            while "result" not in seen:
                await asyncio.sleep(0.01)

    assert (seen["caller"], seen["callee"]) == ("101", "700")
    assert seen["result"] == {"status": "ended"}
    assert VoipTriggerListener.get_call_registry()._calls == {}


async def test_send_resamples_pads_waits_then_hangs_up():
    results = []

    async def speak(input):
        results.append(await act("speak", input["call_id"], audio=silence(0.25, 24000)))

    async with serving(speak):
        async with dial() as ws:
            pbx = FakeAsterisk(ws)
            await pbx.start()
            await pbx.until(lambda: "HANGUP" in pbx.commands)
            assert pbx.commands == ["ANSWER", "MARK_MEDIA", "HANGUP"]
            assert abs(len(pbx.audio) - 0.25 * 32000) <= FRAME
    assert results == [{"status": "completed"}]


@pytest.mark.parametrize("stalled", [False, True])
async def test_flush_interrupts_playback_and_closes_the_source(stalled):
    """Barge-in must work both mid-audio and while waiting on a slow model."""
    results, closed, playing = {}, asyncio.Event(), asyncio.Event()

    async def generate():
        try:
            yield b"\1\0" * 1600
            playing.set()
            if stalled:
                await asyncio.sleep(60)
            while True:
                yield b"\1\0" * 1600
                await asyncio.sleep(0)
        finally:
            closed.set()

    async def workflow(input):
        source = PcmStreamResource(AsyncIterableStreamResource(generate(), "audio/pcm"),
                                   {"sample_rate": 16000, "channels": 1, "bit_depth": 16})
        speaking = asyncio.create_task(act("speak", input["call_id"], audio=source))
        await playing.wait()
        await asyncio.sleep(0.2)
        results["flush"] = await act("flush", input["call_id"])
        results["speak"] = await asyncio.wait_for(speaking, 1)
        results["next"] = await act("speak", input["call_id"], audio=silence(0.1))

    async with serving(workflow):
        async with dial() as ws:
            pbx = FakeAsterisk(ws)
            await pbx.start()
            await pbx.until(lambda: "HANGUP" in pbx.commands)
            assert len(pbx.audio) < 2 * 32000  # never far ahead of the caller

    assert results == {"flush": {"flushed": True}, "speak": {"status": "interrupted"}, "next": {"status": "completed"}}
    await asyncio.wait_for(closed.wait(), 1)
    assert pbx.commands.count("FLUSH_MEDIA") == 1


async def test_rings_until_answered():
    release = asyncio.Event()

    async def workflow(input):
        with pytest.raises(RuntimeError, match="must be answered"):
            await act("speak", input["call_id"], audio=silence(0.1))
        await release.wait()
        await act("answer", input["call_id"])

    async with serving(workflow, auto_answer=False):
        async with dial() as ws:
            pbx = FakeAsterisk(ws)
            await pbx.start()
            await asyncio.sleep(0.1)
            assert pbx.commands == []
            release.set()
            await pbx.until(lambda: pbx.commands == ["ANSWER", "HANGUP"])


async def test_failed_workflow_hangs_up():
    async def workflow(input):
        raise RuntimeError("boom")

    async with serving(workflow):
        async with dial() as ws:
            pbx = FakeAsterisk(ws)
            await pbx.start()
            await pbx.until(lambda: "HANGUP" in pbx.commands)


async def test_refuses_bad_path_credentials_excess_calls_and_formats():
    async def workflow(input):
        await VoipTriggerListener.get_call_registry().get(input["call_id"]).wait_until_ended()

    def status(e):
        return e.value.response.status_code

    async with serving(workflow, max_concurrent_count=1, username="pbx", password="secret"):
        auth = {"additional_headers": {"Authorization": "Basic " + base64.b64encode(b"pbx:secret").decode()}}
        with pytest.raises(websockets.InvalidStatus) as e:
            await dial()
        assert status(e) == 401
        with pytest.raises(websockets.InvalidStatus) as e:
            await dial(path="/other", **auth)
        assert status(e) == 404

        async with dial(**auth) as ws:
            await FakeAsterisk(ws).start(format="ulaw")
            await asyncio.wait_for(ws.wait_closed(), 1)

        async with dial(**auth) as ws:
            pbx = FakeAsterisk(ws)
            await pbx.start()
            await pbx.until(lambda: pbx.commands == ["ANSWER"])
            with pytest.raises(websockets.InvalidStatus) as e:
                await dial(**auth)
            assert status(e) == 503


async def test_unknown_call():
    with pytest.raises(LookupError, match="No live call"):
        await act("listen", "nope")


def test_isolated_runtime_is_rejected():
    with pytest.raises(ValidationError, match="native"):
        phone_config(runtime="process")


@asynccontextmanager
async def manager(on_originate):
    """A stand-in for the Asterisk Manager Interface. `on_originate(request, event)` plays out the call."""
    actions, handlers = [], []

    async def handle(reader, writer):
        def message(**headers):
            writer.write(("".join(f"{k}: {v}\r\n" for k, v in headers.items()) + "\r\n").encode())

        writer.write(b"Asterisk Call Manager/9.0\r\n")
        while True:
            try:
                raw = (await reader.readuntil(b"\r\n\r\n")).decode()
            except (asyncio.IncompleteReadError, ConnectionError):
                return writer.close()
            request = dict(line.split(": ", 1) for line in raw.strip().split("\r\n"))
            actions.append(request)
            ok = request["Action"] != "Login" or request["Secret"] == "pw"
            message(Event="FullyBooted")  # unrelated traffic must be skipped
            message(Response="Success" if ok else "Error", ActionID=request["ActionID"], Message="m")
            if request["Action"] == "Originate":
                handlers.append(asyncio.create_task(on_originate(request, message)))

    server = await asyncio.start_server(handle, "127.0.0.1", 15038)
    try:
        yield actions
    finally:
        server.close()
        for handler in handlers:
            handler.cancel()


async def test_dial_connects_the_answered_call():
    pbx = []

    async def answered(request, event):
        event(Event="OriginateResponse", ActionID=request["ActionID"], Response="Success", Reason=4)
        dial_id = re.fullmatch("MINDOR_DIAL_ID=(.+)", request["Variable"])[1]
        async with dial(f"?dial={dial_id}") as ws:
            pbx.append(FakeAsterisk(ws))
            await pbx[0].start()
            await ws.wait_closed()

    # The listener has no workflow and is "full", yet the outgoing call goes through.
    async with serving(None, workflow=None, max_concurrent_count=1), manager(answered) as actions:
        with pytest.raises(websockets.InvalidStatus):
            await dial()
        call = await phone.run("dial", "run", {"to": "PJSIP/102", "caller_id": "021234"})
        assert (call["status"], call["callee"], call["caller"]) == ("answered", "PJSIP/102", "021234")
        assert (await act("speak", call["id"], audio=silence(0.1)))["status"] == "completed"
        await act("hangup", call["id"])
        assert pbx[0].commands == ["ANSWER", "MARK_MEDIA", "HANGUP"]
    assert (actions[1]["Channel"], actions[1]["CallerID"], actions[1]["Timeout"]) == ("PJSIP/102", "<021234>", "5000")


@pytest.mark.parametrize("cause,status", [(17, "busy"), (19, "no-answer"), (21, "declined"), (1, "unavailable"), (38, "failed"), (None, "unavailable")])
async def test_dial_reports_why_nobody_answered(cause, status):
    async def unanswered(request, event):
        event(Event="OriginateResponse", ActionID=request["ActionID"], Response="Failure", Reason=0)
        event(Event="Hangup", Uniqueid="someone-else", Cause=16)
        if cause is not None:
            event(Event="Hangup", Uniqueid=request["ChannelId"], Cause=cause)

    async with manager(unanswered):
        result = await phone.run("dial", "run", {"to": "PJSIP/102"})
    assert result == {"id": None, "status": status, "callee": "PJSIP/102"}


async def test_cancelled_dial_stops_ringing():
    ringing = asyncio.Event()

    async def ring(request, event):
        ringing.set()

    async with manager(ring) as actions:
        task = asyncio.create_task(phone.run("dial", "run", {"to": "PJSIP/102"}))
        await ringing.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        await asyncio.sleep(0.1)
        assert actions[-1]["Action"] == "Hangup" and actions[-1]["Channel"] == actions[1]["ChannelId"]


@pytest.mark.parametrize("to", ["PJSIP/1&PJSIP/2", "PJSIP/1\r\nAction: Command", "102", "PJSIP/1,s,1"])
async def test_dial_rejects_unsafe_endpoints(to):
    async def never(request, event):
        raise AssertionError

    async with manager(never) as actions:
        with pytest.raises(ValueError, match="Invalid Asterisk endpoint"):
            await phone.run("dial", "run", {"to": to})
    assert [a["Action"] for a in actions] == ["Login"]


def test_dial_requires_manager():
    with pytest.raises(ValidationError, match="'manager' is required"):
        phone_config(manager=None)
