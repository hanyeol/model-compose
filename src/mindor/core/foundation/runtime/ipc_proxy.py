from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict, Optional
from abc import ABC, abstractmethod
from mindor.core.foundation.variable.codec import StreamKind, VariableCodec
from .ipc_message import IpcMessage, IpcMessageType
from .ipc_stream import IpcInboundStream, IpcOutboundStream, IpcStreamReader
import asyncio, time, traceback, ulid

IpcEventCallback = Callable[[Dict[str, Any]], Awaitable[None]]
IpcCallHandler = Callable[[str, Dict[str, Any]], Awaitable[Any]]

class IpcRuntimeProxy(ABC):
    """
    Common base for runtime managers that drive an IPC worker.

    Handles request/response correlation (pending futures), the response-handling
    loop, the start-up STATUS handshake, and standard RUN/STOP message shaping.

    Messages travel as bytes (produced by `IpcMessage.serialize`). Subclasses are
    responsible for:
    - Spawning and tearing down the child process / transport (`start` / `stop`).
    - Implementing `_send_message` / `_recv_message` over their chosen transport.

    Stream multiplexing:
    - `_outbound_streams`: streams the manager produces (RUN inputs).
    - `_inbound_streams`: streams the manager receives (RESULT outputs).
    Both are keyed by stream_id (ULID).
    """
    def __init__(self, worker_id: str):
        self.worker_id = worker_id

        # Subclass hook invoked when the worker sends a CALL — resolves the
        # referenced component and runs the request. `_inbound_calls` tracks
        # the in-flight handler task so CALL_CANCEL can abort it.
        self.on_call: Optional[IpcCallHandler] = None

        self._pending_requests: Dict[str, asyncio.Future] = {}
        self._event_callbacks: Dict[str, IpcEventCallback] = {}
        self._inbound_calls: Dict[str, asyncio.Task] = {}
        self._response_task: Optional[asyncio.Task] = None
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None

        self._start_timeout: Optional[float] = None
        self._stop_timeout: Optional[float] = None
        # Fire-and-forget HEARTBEAT interval. `None` or <= 0 disables the sender.
        self._heartbeat_interval: Optional[float] = None

        self._codec: VariableCodec = VariableCodec()
        self._inbound_streams: Dict[str, IpcInboundStream] = {}
        self._outbound_streams: Dict[str, IpcOutboundStream] = {}

        # Latched when the response loop observes EOF so new `request()` calls
        # fail fast instead of sending on a dead transport (which would surface
        # as a noisy RuntimeError / BrokenPipeError from the subclass).
        # `_closed_event` wakes external supervisors without polling. Never
        # cleared — a proxy instance represents one session; the next session
        # uses a new instance.
        self._closed: bool = False
        self._closed_event: asyncio.Event = asyncio.Event()

        # Set at the start of `stop()` so external supervisors can tell an
        # orderly shutdown from a crash when they wake from `wait_until_closed()`.
        self._stop_requested: bool = False

    @property
    def closed(self) -> bool:
        """True once the response loop has observed transport EOF."""
        return self._closed

    @property
    def stop_requested(self) -> bool:
        """True once `stop()` has been entered — distinguishes orderly shutdown
        from transport crash for restart policies."""
        return self._stop_requested

    async def start(self) -> None:
        self._loop = asyncio.get_event_loop()

        await self._start()

        if self._heartbeat_interval and self._heartbeat_interval > 0:
            self._heartbeat_task = asyncio.create_task(self._send_heartbeats())

    async def stop(self) -> None:
        self._stop_requested = True

        if self._heartbeat_task is not None:
            self._heartbeat_task.cancel()

            try:
                await self._heartbeat_task
            except (asyncio.CancelledError, Exception):
                pass

            self._heartbeat_task = None

        try:
            await self._stop()
        finally:
            # Ensure `wait_until_closed()` returns even when the worker
            # ignored STOP or `_stop()` timed out and cancelled the response
            # task — the transport-EOF path would otherwise never fire.
            self._closed = True
            self._closed_event.set()

    async def request(self, payload: Dict[str, Any], on_event: Optional[IpcEventCallback] = None) -> Any:
        if self._closed:
            raise ConnectionError("worker transport closed")

        request_id = ulid.ulid()
        encoded_payload = self._codec.encode(
            payload,
            on_stream_encode=self._build_outbound_stream_handler("run", request_id),
        )

        future: asyncio.Future = self._loop.create_future()
        self._pending_requests[request_id] = future

        if on_event is not None:
            self._event_callbacks[request_id] = on_event

        try:
            await self._send_message(IpcMessage(
                type=IpcMessageType.RUN,
                request_id=request_id,
                payload=encoded_payload,
            ).serialize())
        except Exception as e:
            # The transport tore down between our entry check and the send —
            # normalize so callers always see ConnectionError on a dead worker.
            self._pending_requests.pop(request_id, None)
            self._event_callbacks.pop(request_id, None)

            if self._closed:
                raise ConnectionError("worker transport closed") from e

            raise ConnectionError(f"send failed on worker '{self.worker_id}': {e}") from e

        try:
            return await future
        except asyncio.CancelledError:
            # Best-effort: tell the worker to stop the in-flight request so it
            # doesn't run to completion after the caller has abandoned it.
            if not self._closed:
                try:
                    await self._send_message(IpcMessage(
                        type=IpcMessageType.CANCEL,
                        request_id=request_id,
                    ).serialize())
                except Exception:
                    pass

                await self._abort_streams_for_owner("run", request_id)

            raise
        finally:
            self._pending_requests.pop(request_id, None)
            self._event_callbacks.pop(request_id, None)

    async def wait_until_closed(self) -> None:
        """Block until the session closes. Returns immediately if already closed."""
        await self._closed_event.wait()

    async def _wait_for_ready(self) -> None:
        """Block until the worker publishes STATUS=ready, or raise on timeout/error."""
        deadline = time.monotonic() + self._start_timeout if self._start_timeout is not None else None

        while True:
            if deadline is not None:
                time_left = deadline - time.monotonic()

                if time_left <= 0:
                    raise TimeoutError(f"Worker '{self.worker_id}' did not start within {self._start_timeout}s")
            else:
                time_left = None

            try:
                data = await asyncio.wait_for(self._recv_message(), timeout=time_left)
            except asyncio.TimeoutError:
                raise TimeoutError(f"Worker '{self.worker_id}' did not start within {self._start_timeout}s")

            if data is None:
                raise RuntimeError(f"Worker '{self.worker_id}' exited before becoming ready")

            message = IpcMessage.deserialize(data)
            payload = message.payload or {}

            if message.type == IpcMessageType.ERROR:
                raise RuntimeError(f"Worker '{self.worker_id}' failed to start: {self._format_error(payload)}")

            if message.type == IpcMessageType.STATUS:
                if payload.get("status") == "ready":
                    return

    async def _handle_responses(self) -> None:
        """Drain messages from the channel and resolve pending futures."""
        try:
            while True:
                data = await self._recv_message()

                if data is None:
                    self._handle_transport_eof()
                    break

                message = IpcMessage.deserialize(data)

                if message.type in (
                    IpcMessageType.STREAM_PULL,
                    IpcMessageType.STREAM_CHUNK,
                    IpcMessageType.STREAM_END,
                    IpcMessageType.STREAM_ABORT,
                    IpcMessageType.STREAM_CLOSE,
                ):
                    await self._handle_stream_message(message)

                    continue

                if message.type == IpcMessageType.CALL:
                    call_id = message.request_id

                    if call_id:
                        task = asyncio.create_task(self._handle_inbound_call(call_id, message.payload or {}))
                        self._inbound_calls[call_id] = task
                        task.add_done_callback(lambda _t, cid=call_id: self._inbound_calls.pop(cid, None))

                    continue

                if message.type == IpcMessageType.CALL_CANCEL:
                    call_id = message.request_id
                    if call_id:
                        task = self._inbound_calls.get(call_id)
                        if task is not None and not task.done():
                            # Running handler: its own CancelledError branch
                            # will owner-sweep the streams it registered.
                            task.cancel()
                        else:
                            # Handler already returned, but the streams it put
                            # in CALL_RESULT are orphaned — the worker will
                            # never consume them. Abort them so pumps don't
                            # tick forever against a disinterested consumer.
                            asyncio.create_task(self._abort_streams_for_owner("call", call_id))

                    continue

                if not message.request_id:
                    continue

                payload = message.payload or {}

                if message.type == IpcMessageType.EVENT:
                    callback = self._event_callbacks.get(message.request_id)
                    if callback is not None:
                        try:
                            await callback(payload)
                        except Exception:
                            pass

                    continue

                future = self._pending_requests.get(message.request_id)

                if future is None or future.done():
                    continue

                if message.type == IpcMessageType.RESULT:
                    output = self._codec.decode(
                        payload.get("output"),
                        on_stream_decode=self._handle_inbound_stream,
                    )
                    future.set_result(output)

                    continue

                if message.type == IpcMessageType.ERROR:
                    future.set_exception(Exception(self._format_error(payload)))

                    continue
        except asyncio.CancelledError:
            pass

    def _handle_transport_eof(self) -> None:
        """Mark the session closed, fail pending requests, abort inbound
        streams, and cancel orphaned inbound calls so later `request()` calls
        fail fast."""
        self._closed = True
        self._closed_event.set()

        for stream in list(self._inbound_streams.values()):
            stream.push_abort()

        self._inbound_streams.clear()
        self._outbound_streams.clear()

        for future in list(self._pending_requests.values()):
            if not future.done():
                future.set_exception(ConnectionError("worker transport closed"))

        self._pending_requests.clear()
        self._event_callbacks.clear()

        # Worker is gone — any in-flight CALL it issued is orphaned.
        for task in list(self._inbound_calls.values()):
            if not task.done():
                task.cancel()

        self._inbound_calls.clear()

    def _handle_inbound_stream(self, variable: Dict[str, Any]) -> Any:
        stream_id = variable["id"]
        kind = StreamKind(variable.get("kind", StreamKind.BYTES.value))
        stream = IpcInboundStream(stream_id=stream_id, kind=kind, codec=self._codec)

        self._inbound_streams[stream_id] = stream

        return stream.build_resource(
            IpcStreamReader(
                stream,
                on_pull=self._send_stream_pull_message,
                on_close=self._send_stream_close_message,
            ),
            variable.get("content_type"),
            variable.get("filename"),
            variable.get("size"),
            variable.get("attrs") or {},
            is_fragmented=bool(variable.get("is_fragmented", False)),
        )

    def _build_outbound_stream_handler(
        self,
        owner_kind: str,
        owner_id: str,
    ) -> Callable[[str, Any, StreamKind], None]:
        """Build a stream-encode callback that tags each registered stream with
        its owning request / call. The owner tag is what `_abort_streams_for_owner`
        later uses to pick which streams to abort on cancel."""
        def _handle_outbound_stream(stream_id: str, source: Any, kind: StreamKind) -> None:
            self._outbound_streams[stream_id] = IpcOutboundStream(
                stream_id=stream_id,
                kind=kind,
                source=source,
                codec=self._codec,
                owner_kind=owner_kind,
                owner_id=owner_id,
            )

        return _handle_outbound_stream

    async def _handle_stream_message(self, message: IpcMessage) -> None:
        payload = message.payload or {}
        stream_id = payload.get("stream_id")
        if not stream_id:
            return

        if message.type == IpcMessageType.STREAM_PULL:
            # Spawn pump as a child task so the dispatch loop can still process
            # STREAM_CLOSE / STREAM_ABORT for this same stream mid-pull — the
            # handler cancels the pump task to interrupt a slow iterator.
            asyncio.create_task(self._pump_outbound_chunk(stream_id))

            return

        if message.type == IpcMessageType.STREAM_CHUNK:
            stream = self._inbound_streams.get(stream_id)

            if stream is None or stream.closed:
                return

            # BYTES chunks travel in the binary trailer; other kinds ride in payload.data.
            data = message.binary if stream.kind == StreamKind.BYTES else payload.get("data")
            chunk = stream.decode_chunk(data, on_stream_decode=self._handle_inbound_stream)
            stream.queue.put_nowait(chunk)

            return

        if message.type == IpcMessageType.STREAM_END:
            stream = self._inbound_streams.pop(stream_id, None)

            if stream is not None:
                stream.push_end()

            return

        if message.type == IpcMessageType.STREAM_ABORT:
            stream = self._inbound_streams.pop(stream_id, None)

            if stream is not None:
                stream.push_abort()

            outbound = self._outbound_streams.pop(stream_id, None)

            if outbound is not None:
                await outbound.aclose()

            return

        if message.type == IpcMessageType.STREAM_CLOSE:
            outbound = self._outbound_streams.pop(stream_id, None)

            if outbound is not None:
                await outbound.aclose()

            return

    async def _handle_inbound_call(self, call_id: str, payload: Dict[str, Any]) -> None:
        """Execute a CALL from the worker and reply with CALL_RESULT / CALL_ERROR.

        The handler receives the fully decoded payload — streams/tensors inside
        are reconstituted the same way RUN inputs are. The returned value is
        re-encoded on the way back so the worker also sees native objects.
        """
        if self.on_call is None:
            await self._send_call_error_message(call_id, "no CALL handler registered on this proxy")

            return

        try:
            decoded_payload = self._codec.decode(payload, on_stream_decode=self._handle_inbound_stream)
            output = await self.on_call(call_id, decoded_payload)
            encoded_output = self._codec.encode(
                output,
                on_stream_encode=self._build_outbound_stream_handler("call", call_id),
            )

            await self._send_call_result_message(call_id, encoded_output)
        except asyncio.CancelledError:
            await self._abort_streams_for_owner("call", call_id)
            await self._send_call_error_message(call_id, "CALL was cancelled")

            raise
        except Exception as e:
            await self._abort_streams_for_owner("call", call_id)
            await self._send_call_error_message(call_id, e)

    async def _pump_outbound_chunk(self, stream_id: str) -> None:
        """Send exactly one chunk (or STREAM_END) in response to a STREAM_PULL.

        Credit=1 model: one PULL = one CHUNK or one END/ABORT.
        """
        stream = self._outbound_streams.get(stream_id)

        if stream is None or stream.closed:
            return

        try:
            chunk = await stream.next_chunk()
        except StopAsyncIteration:
            await self._send_stream_end_message(stream_id)
            self._outbound_streams.pop(stream_id, None)

            return
        except asyncio.CancelledError:
            # We cancelled this pull ourselves (via `aclose()`) to tear down a
            # slow iterator — not an upstream task cancel. Swallow it; the
            # STREAM_CLOSE/ABORT handler already sent the wire message and
            # removed us from `_outbound_streams`.
            return
        except Exception as e:
            await self._send_stream_abort_message(stream_id, str(e))
            self._outbound_streams.pop(stream_id, None)

            return

        # If close/abort landed between pull and send, don't ship an orphaned
        # chunk. The handler already evicted us; just drop it.
        if stream.closed:
            return

        try:
            chunk = stream.encode_chunk(
                chunk,
                on_stream_encode=self._build_outbound_stream_handler(stream.owner_kind, stream.owner_id),
            )
        except Exception as e:
            await self._send_stream_abort_message(stream_id, str(e))
            self._outbound_streams.pop(stream_id, None)

            return

        await self._send_stream_chunk_message(stream_id, stream.seq, chunk)
        stream.seq += 1

    async def _abort_streams_for_owner(self, owner_kind: str, owner_id: str) -> None:
        """Abort every outbound stream tagged with the given owner — used when
        the owning RUN/CALL is cancelled so pumps don't keep ticking against a
        dead handler. Also tears down the source iterator so its `finally`
        blocks run (not just marks the stream closed)."""
        matches = [
            (stream_id, stream) for stream_id, stream in self._outbound_streams.items()
            if stream.owner_kind == owner_kind and stream.owner_id == owner_id and not stream.closed
        ]

        for stream_id, stream in matches:
            self._outbound_streams.pop(stream_id, None)

            try:
                await self._send_stream_abort_message(stream_id, "owner cancelled")
            except Exception:
                pass

            try:
                await stream.aclose()
            except Exception:
                pass

    async def _send_start_message(self, payload: Optional[Dict[str, Any]] = None) -> None:
        await self._send_message(IpcMessage(
            type=IpcMessageType.START,
            payload=payload,
        ).serialize())

    async def _send_stop_message(self) -> None:
        await self._send_message(IpcMessage(
            type=IpcMessageType.STOP,
            request_id=ulid.ulid()
        ).serialize())

    async def _send_heartbeats(self) -> None:
        """Keep the worker's idle watchdog armed. Fire-and-forget."""
        try:
            while not self._closed:
                await asyncio.sleep(self._heartbeat_interval)

                if self._closed:
                    return

                try:
                    await self._send_message(IpcMessage(
                        type=IpcMessageType.HEARTBEAT,
                    ).serialize())
                except Exception:
                    return
        except asyncio.CancelledError:
            pass

    async def _send_call_result_message(self, call_id: str, output: Any) -> None:
        await self._send_message(IpcMessage(
            type=IpcMessageType.CALL_RESULT,
            request_id=call_id,
            payload={ "output": output },
        ).serialize())

    async def _send_call_error_message(self, call_id: str, error: Any) -> None:
        if isinstance(error, BaseException):
            payload = {
                "error":     str(error) or type(error).__name__,
                "traceback": "".join(traceback.format_exception(type(error), error, error.__traceback__)),
            }
        else:
            payload = { "error": str(error) }

        await self._send_message(IpcMessage(
            type=IpcMessageType.CALL_ERROR,
            request_id=call_id,
            payload=payload,
        ).serialize())

    async def _send_stream_pull_message(self, stream_id: str) -> None:
        await self._send_message(IpcMessage(
            type=IpcMessageType.STREAM_PULL,
            payload={ "stream_id": stream_id },
        ).serialize())

    async def _send_stream_close_message(self, stream_id: str) -> None:
        await self._send_message(IpcMessage(
            type=IpcMessageType.STREAM_CLOSE,
            payload={ "stream_id": stream_id },
        ).serialize())

    async def _send_stream_chunk_message(self, stream_id: str, seq: int, data: Any) -> None:
        # BYTES chunks travel out-of-band in the binary trailer to avoid base64 overhead.
        if isinstance(data, (bytes, bytearray)):
            message = IpcMessage(
                type=IpcMessageType.STREAM_CHUNK,
                payload={ "stream_id": stream_id, "seq": seq },
                binary=bytes(data),
            )
        else:
            message = IpcMessage(
                type=IpcMessageType.STREAM_CHUNK,
                payload={ "stream_id": stream_id, "seq": seq, "data": data },
            )

        await self._send_message(message.serialize())

    async def _send_stream_end_message(self, stream_id: str) -> None:
        await self._send_message(IpcMessage(
            type=IpcMessageType.STREAM_END,
            payload={ "stream_id": stream_id },
        ).serialize())

    async def _send_stream_abort_message(self, stream_id: str, error: str) -> None:
        await self._send_message(IpcMessage(
            type=IpcMessageType.STREAM_ABORT,
            payload={ "stream_id": stream_id, "error": error },
        ).serialize())

    @staticmethod
    def _format_error(payload: Dict[str, Any]) -> str:
        message = payload.get("error") or "Unknown error"
        traceback = payload.get("traceback")

        if traceback:
            return f"{message}\n\nWorker traceback:\n{traceback}"

        return message

    @abstractmethod
    async def _start(self) -> None:
        pass

    @abstractmethod
    async def _stop(self) -> None:
        pass

    @abstractmethod
    async def _send_message(self, message: bytes) -> None:
        """Send one serialized IPC message over the transport."""
        pass

    @abstractmethod
    async def _recv_message(self) -> Optional[bytes]:
        """Receive one serialized IPC message, or return None on EOF/shutdown."""
        pass
