from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Dict, Any
from mindor.core.logger import logging
from ...call import VoipCall
import asyncio, json

if TYPE_CHECKING:
    from websockets.asyncio.server import ServerConnection

# Asterisk's signed linear formats, all s16le mono.
_SAMPLE_RATES: Dict[str, int] = {
    "slin":    8000,
    "slin12":  12000,
    "slin16":  16000,
    "slin24":  24000,
    "slin32":  32000,
    "slin44":  44100,
    "slin48":  48000,
}

# Asterisk closes the connection to confirm a hangup; past this it is closed from our side.
_HANGUP_TIMEOUT = 2.0

class AsteriskVoipCall(VoipCall):
    """A call carried by Asterisk's chan_websocket in JSON control message mode."""
    def __init__(self, websocket: ServerConnection, **kwargs: Any):
        super().__init__(**kwargs)

        self.websocket: ServerConnection = websocket

        self._marks: Dict[str, asyncio.Event] = {}
        self._mark_count: int = 0
        self._can_send: asyncio.Event = asyncio.Event()
        self._can_send.set()

    @classmethod
    async def accept(
        cls,
        websocket: ServerConnection,
        id: str,
        caller: Optional[str] = None,
        callee: Optional[str] = None,
        timeout: float = 5.0,
    ) -> AsteriskVoipCall:
        """Read the MEDIA_START event that opens every call and build the call from it."""
        message = await asyncio.wait_for(websocket.recv(), timeout)

        try:
            event = json.loads(message)
        except (ValueError, UnicodeDecodeError):
            raise ValueError("Expected JSON control messages from Asterisk; add 'f(json)' to the WebSocket dial string")

        if not isinstance(event, dict) or event.get("event") != "MEDIA_START":
            raise ValueError("Expected a MEDIA_START event at the start of the call")

        audio_format = event.get("format")

        if audio_format not in _SAMPLE_RATES:
            raise ValueError(f"Unsupported call audio format {audio_format!r}; use 'c(slin16)' in the WebSocket dial string")

        return cls(
            websocket,
            id=id,
            sample_rate=_SAMPLE_RATES[audio_format],
            frame_size=int(event["optimal_frame_size"]),
            caller=caller,
            callee=callee,
            attrs={ "channel_id": event.get("channel_id") },
        )

    async def serve(self) -> None:
        """Pump the connection until the call ends."""
        try:
            async for message in self.websocket:
                if isinstance(message, bytes):
                    self._push_audio(message)
                else:
                    self._handle_event(message)
        except Exception as e:
            from websockets.exceptions import ConnectionClosed

            # An abrupt close is an ordinary way for a call to end.
            if not isinstance(e, ConnectionClosed):
                raise
        finally:
            self._end()

    def _handle_event(self, message: str) -> None:
        try:
            event = json.loads(message)
        except ValueError:
            logging.warning("Call %s: ignored a malformed control message", self.id)
            return

        name = event.get("event")

        if name == "MEDIA_MARK_PROCESSED":
            mark = self._marks.get(event.get("correlation_id"))

            if mark is not None:
                mark.set()
        elif name == "MEDIA_XOFF":
            self._can_send.clear()
        elif name == "MEDIA_XON":
            self._can_send.set()
        elif name == "ERROR":
            logging.warning("Call %s: Asterisk reported an error: %s", self.id, event.get("error_text"))

    async def _send_answer(self) -> None:
        await self._send_command("ANSWER")

    async def _send_hangup(self) -> None:
        await self._send_command("HANGUP")

        try:
            await asyncio.wait_for(self.wait_until_ended(), _HANGUP_TIMEOUT)
        except asyncio.TimeoutError:
            await self.websocket.close()

    async def _send_audio(self, data: bytes) -> None:
        if not self._can_send.is_set():
            await self._race(self._can_send.wait())

            if self._stop_reason():
                return

        await self._send(data)

    async def _send_flush(self) -> None:
        # Flushing empties Asterisk's queue, which clears XOFF without an XON.
        await self._send_command("FLUSH_MEDIA")
        self._can_send.set()

    async def _drain(self) -> None:
        mark_id = f"mark-{self._mark_count}"

        self._marks[mark_id] = asyncio.Event()
        self._mark_count += 1

        try:
            await self._send_command("MARK_MEDIA", correlation_id=mark_id)
            await self._marks[mark_id].wait()
        finally:
            del self._marks[mark_id]

    async def _send_command(self, command: str, **params: Any) -> None:
        await self._send(json.dumps({ "command": command, **params }))

    async def _send(self, message: Any) -> None:
        from websockets.exceptions import ConnectionClosed

        try:
            await self.websocket.send(message)
        except ConnectionClosed:
            # serve() sees the same close and ends the call.
            await self.wait_until_ended()
