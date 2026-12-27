from __future__ import annotations

from typing import Literal, Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import ABC, abstractmethod
from enum import Enum
from mindor.core.foundation.streaming.resources import StreamResource
from mindor.core.logger import logging
import asyncio, collections, time

# Audio kept for a subscriber that has fallen behind. Past this the oldest audio
# is dropped so a stalled subscriber can never delay the call indefinitely.
_MAX_RECEIVE_BACKLOG = 30.0

# How far playback may run ahead of what the caller has heard. Bounds the
# backend's queue, and with it the audio thrown away by flush().
_MAX_PLAYOUT_LEAD = 1.0

class VoipCallStatus(str, Enum):
    RINGING  = "ringing"
    ANSWERED = "answered"
    ENDED    = "ended"

VoipPlaybackStatus = Literal[ "completed", "interrupted", "ended" ]

class VoipCallStreamResource(StreamResource):
    """Live caller audio (s16le mono) from the moment of subscription until the call ends."""
    def __init__(self, call: VoipCall):
        super().__init__("audio/pcm", None)

        self.call: VoipCall = call

        self._chunks: collections.deque[bytes] = collections.deque()
        self._size: int = 0
        self._max_size: int = int(_MAX_RECEIVE_BACKLOG * call.bytes_per_second)
        self._dropped_bytes: int = 0
        self._ended: bool = False
        self._event: asyncio.Event = asyncio.Event()

    def push(self, chunk: bytes) -> None:
        self._chunks.append(chunk)
        self._size += len(chunk)

        while self._size > self._max_size:
            dropped = self._chunks.popleft()
            self._size -= len(dropped)

            if not self._dropped_bytes:
                logging.warning("Call %s: receiver is too slow; dropping the oldest caller audio", self.call.id)

            self._dropped_bytes += len(dropped)

        self._event.set()

    def end(self) -> None:
        self._ended = True
        self._event.set()

    async def close(self) -> None:
        self.call.unsubscribe(self)
        self.end()

    async def _iterate_stream(self) -> AsyncIterator[bytes]:
        try:
            while True:
                while self._chunks:
                    chunk = self._chunks.popleft()
                    self._size -= len(chunk)
                    yield chunk

                if self._ended:
                    return

                self._event.clear()
                await self._event.wait()
        finally:
            self.call.unsubscribe(self)

class VoipCall(ABC):
    """One live phone call. Audio in both directions is s16le mono at `sample_rate`.

    A backend feeds caller audio in through `_push_audio`, reports the end of
    the call through `_end`, and implements the `_send_*` hooks. All methods
    must be called on the event loop that owns the connection.
    """
    def __init__(
        self,
        id: str,
        sample_rate: int,
        frame_size: int,
        caller: Optional[str] = None,
        callee: Optional[str] = None,
        attrs: Optional[Dict[str, Any]] = None,
    ):
        self.id: str = id
        self.sample_rate: int = sample_rate
        self.frame_size: int = frame_size  # bytes; audio is sent in whole frames
        self.caller: Optional[str] = caller
        self.callee: Optional[str] = callee
        self.attrs: Dict[str, Any] = attrs or {}
        self.status: VoipCallStatus = VoipCallStatus.RINGING

        self._subscribers: List[VoipCallStreamResource] = []
        self._playback_lock: asyncio.Lock = asyncio.Lock()
        self._playout_time: float = 0.0  # when the caller will have heard everything sent so far
        self._ended_event: asyncio.Event = asyncio.Event()
        self._interrupted_event: asyncio.Event = asyncio.Event()
        self._hangup_task: Optional[asyncio.Task] = None  # awaits the triggering workflow, then hangs up

    @property
    def bytes_per_second(self) -> int:
        return self.sample_rate * 2

    @property
    def ended(self) -> bool:
        return self._ended_event.is_set()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id":          self.id,
            "caller":      self.caller,
            "callee":      self.callee,
            "status":      self.status.value,
            "sample_rate": self.sample_rate,
            **self.attrs,
        }

    async def answer(self) -> None:
        if self.ended:
            raise RuntimeError(f"Call {self.id} has already ended")

        if self.status == VoipCallStatus.RINGING:
            await self._send_answer()
            self.status = VoipCallStatus.ANSWERED

    async def hangup(self) -> None:
        if not self.ended:
            await self._send_hangup()

    async def wait_until_ended(self) -> None:
        await self._ended_event.wait()

    def subscribe(self) -> VoipCallStreamResource:
        stream = VoipCallStreamResource(self)

        if self.ended:
            stream.end()
        else:
            self._subscribers.append(stream)

        return stream

    def unsubscribe(self, stream: VoipCallStreamResource) -> None:
        if stream in self._subscribers:
            self._subscribers.remove(stream)

    def set_hangup_task(self, task: asyncio.Task) -> None:
        """Keep the auto-hangup task alive so it is not garbage collected mid-call."""
        self._hangup_task = task

    async def play(self, frames: AsyncIterator[bytes], wait_for_finish: bool = True) -> VoipPlaybackStatus:
        """Play PCM chunks to the caller in real time.

        Playbacks on one call are serialized. Stops early, closing `frames`,
        when the call ends or flush() is called.
        """
        async with self._playback_lock:
            if self.status == VoipCallStatus.RINGING:
                raise RuntimeError(f"Call {self.id} must be answered before audio can be sent")

            self._interrupted_event.clear()

            try:
                return await self._play(frames, wait_for_finish)
            finally:
                closer = getattr(frames, "aclose", None)

                if closer is not None:
                    await closer()

    async def flush(self) -> bool:
        """Drop audio the caller has not heard yet and stop the current playback.
        Returns whether there was anything to stop."""
        if self.ended:
            return False

        active = self._playback_lock.locked() or self._playout_time > time.monotonic()

        if self._playback_lock.locked():
            self._interrupted_event.set()

        self._playout_time = 0.0
        await self._send_flush()

        return active

    async def _play(self, frames: AsyncIterator[bytes], wait_for_finish: bool) -> VoipPlaybackStatus:
        buffer = bytearray()

        while True:
            # The source may be a model still generating, so a flush or hangup
            # has to be able to break into the wait for its next chunk.
            chunk = await self._race(self._next_chunk(frames))
            stop_reason = self._stop_reason()

            if stop_reason:
                return stop_reason

            if chunk is None:
                break

            buffer.extend(chunk)
            size = len(buffer) // self.frame_size * self.frame_size

            if size and not await self._send_frames(bytes(buffer[:size])):
                return self._stop_reason()

            del buffer[:size]

        if buffer:
            buffer = bytes(buffer).ljust(self.frame_size, b"\0")

            if not await self._send_frames(buffer):
                return self._stop_reason()

        if wait_for_finish:
            await self._race(self._drain())

        return self._stop_reason() or "completed"

    async def _next_chunk(self, frames: AsyncIterator[bytes]) -> Optional[bytes]:
        return await anext(frames, None)

    async def _send_frames(self, data: bytes) -> bool:
        # 100 ms per message keeps the overhead low and the reaction to a flush fast.
        step = self.frame_size * max(1, int(self.bytes_per_second * 0.1) // self.frame_size)

        for offset in range(0, len(data), step):
            lead = self._playout_time - time.monotonic()

            if lead > _MAX_PLAYOUT_LEAD:
                await self._race(asyncio.sleep(lead - _MAX_PLAYOUT_LEAD))

            if self._stop_reason():
                return False

            chunk = data[offset:offset + step]
            self._playout_time = max(self._playout_time, time.monotonic()) + len(chunk) / self.bytes_per_second
            await self._send_audio(chunk)

        return not self._stop_reason()

    def _stop_reason(self) -> Optional[VoipPlaybackStatus]:
        if self.ended:
            return "ended"

        if self._interrupted_event.is_set():
            return "interrupted"

        return None

    async def _race(self, awaitable: Any) -> Any:
        """Await `awaitable`, giving up (and cancelling it) once the call ends or is flushed."""
        task  = asyncio.ensure_future(awaitable)
        stops = [ asyncio.ensure_future(self._ended_event.wait()), asyncio.ensure_future(self._interrupted_event.wait()) ]

        try:
            await asyncio.wait([ task, *stops ], return_when=asyncio.FIRST_COMPLETED)

            return task.result() if task.done() else None
        finally:
            for pending in (task, *stops):
                pending.cancel()

            await asyncio.gather(task, *stops, return_exceptions=True)

    def _push_audio(self, chunk: bytes) -> None:
        for subscriber in self._subscribers:
            subscriber.push(chunk)

    def _end(self) -> None:
        self.status = VoipCallStatus.ENDED
        self._ended_event.set()

        for subscriber in list(self._subscribers):
            subscriber.end()

        self._subscribers.clear()

    @abstractmethod
    async def _send_answer(self) -> None:
        pass

    @abstractmethod
    async def _send_hangup(self) -> None:
        pass

    @abstractmethod
    async def _send_audio(self, data: bytes) -> None:
        pass

    @abstractmethod
    async def _send_flush(self) -> None:
        pass

    @abstractmethod
    async def _drain(self) -> None:
        """Return once the caller has heard everything sent so far."""
        pass
