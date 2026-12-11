from __future__ import annotations

from typing import List, Optional, Sequence
from mindor.core.logger import logging
from .ipc_channel import IpcChannel, IpcChannelListener
from .ipc_frame import IpcFrame
from .ipc_message import IpcMessage, IpcMessageType
from .ipc_stdio_channel import IpcStdioChannel, IpcStdioWorkerFactory
import asyncio, sys

class IpcDispatcher:
    """Composes an ``IpcChannelListener`` with per-channel subprocess
    bridging.

    One dispatcher per machine; one subprocess per accepted channel.
    Transport is pluggable via the listener — WebSocket for cloud (proxy
    constraint), SSH-tunnel for self-provided hosts — and the dispatch
    logic (spawn + pump frames) is identical, so a new transport only
    needs a new listener.

    Byte framing on the stdin/stdout side matches the IPC wire format
    (prefix + header + binary, via ``IpcFrame``): the dispatcher reads
    the prefix, then the declared body, and ships the complete frame as
    one ``channel.send`` call — symmetric in reverse. No JSON header
    parsing happens here.

    Expected usage inside a pod entrypoint::

        listener = IpcWebSocketListener(auth_token, host, port, ...)
        dispatcher = IpcDispatcher(listener, "mindor.core.component.runtime.machine.worker")
        asyncio.run(dispatcher.serve())
    """

    # How long to wait for a subprocess to exit after its channel drops
    # before escalating to terminate/kill. EOF on stdin should suffice;
    # the budget covers slow teardown (model unload, GPU memory free).
    _SUBPROCESS_EXIT_TIMEOUT:    float = 20.0
    _SUBPROCESS_TERMINATE_GRACE: float = 5.0

    def __init__(
        self,
        listener: IpcChannelListener,
        worker_module: str,
        worker_args: Sequence[str] = (),
    ) -> None:
        self.listener: IpcChannelListener = listener
        self.worker_module: str = worker_module
        self.worker_args: List[str] = list(worker_args)

    async def serve(self) -> None:
        """Run the listener until it closes, spawning + bridging one
        subprocess per accepted channel. Blocks the calling coroutine.

        The per-channel handler is defined inline: for each accepted
        channel it spawns a worker subprocess and pumps IPC frames in
        both directions until the subprocess exits or the channel
        reports EOF. On teardown the counterpart task is cancelled and
        the subprocess is terminated/killed if it does not exit on its
        own after ``_SUBPROCESS_EXIT_TIMEOUT``.
        """
        async def _run_session(channel: IpcChannel) -> None:
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                self.worker_module,
                *self.worker_args,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
            )

            logging.info(
                "ipc-dispatcher: spawned worker subprocess pid=%d module=%s",
                process.pid, self.worker_module,
            )

            channel_to_process_task = asyncio.create_task(self._pump_channel_to_process(channel, process))
            process_to_channel_task = asyncio.create_task(self._pump_process_to_channel(process, channel))

            try:
                await asyncio.wait(
                    { channel_to_process_task, process_to_channel_task },
                    return_when=asyncio.FIRST_COMPLETED,
                )
            finally:
                for task in (channel_to_process_task, process_to_channel_task):
                    if not task.done():
                        task.cancel()

                await asyncio.gather(channel_to_process_task, process_to_channel_task, return_exceptions=True)
                await self._terminate_subprocess(process)

                try:
                    await channel.close()
                except Exception:
                    pass

                logging.info(
                    "ipc-dispatcher: worker subprocess pid=%d exited rc=%s",
                    process.pid, process.returncode,
                )

        await self.listener.serve(_run_session)

    @staticmethod
    async def _pump_channel_to_process(channel: IpcChannel, process: asyncio.subprocess.Process) -> None:
        try:
            while True:
                frame = await channel.recv()

                if frame is None:
                    break

                process.stdin.write(frame)
                await process.stdin.drain()
        except (BrokenPipeError, ConnectionResetError):
            # Subprocess exited while we still had buffered frames.
            pass
        finally:
            # Close stdin so the worker's dispatch loop observes EOF and
            # falls through to its shutdown `finally`.
            try:
                process.stdin.close()
            except Exception:
                pass

    @staticmethod
    async def _pump_process_to_channel(process: asyncio.subprocess.Process, channel: IpcChannel) -> None:
        reader = process.stdout

        while True:
            prefix = await IpcDispatcher._read_exactly(reader, IpcFrame.prefix_size())

            if prefix is None:
                return

            body = await IpcDispatcher._read_exactly(reader, IpcFrame.body_length(prefix))

            if body is None:
                return

            try:
                await channel.send(prefix + body)
            except Exception:
                return

    @staticmethod
    async def _read_exactly(reader: asyncio.StreamReader, length: int) -> Optional[bytes]:
        try:
            return await reader.readexactly(length)
        except asyncio.IncompleteReadError:
            return None

    @classmethod
    async def _terminate_subprocess(cls, process: asyncio.subprocess.Process) -> None:
        """Wait for the worker to exit on its own after EOF on stdin;
        escalate to terminate/kill only if it misses the grace window."""
        if process.returncode is not None:
            return

        try:
            await asyncio.wait_for(process.wait(), timeout=cls._SUBPROCESS_EXIT_TIMEOUT)
            return
        except asyncio.TimeoutError:
            pass

        try:
            process.terminate()
        except ProcessLookupError:
            return

        try:
            await asyncio.wait_for(process.wait(), timeout=cls._SUBPROCESS_TERMINATE_GRACE)
            return
        except asyncio.TimeoutError:
            pass

        try:
            process.kill()
        except ProcessLookupError:
            return

        await process.wait()

class IpcStdioDispatcher:
    """Composes an ``IpcChannelListener`` with per-channel in-process
    worker construction.

    Parallel to ``IpcDispatcher`` — both call ``listener.serve(handler)``
    where the handler owns the per-channel worker lifecycle — but where
    ``IpcDispatcher`` spawns a fresh subprocess per accepted channel and
    pumps IPC frames between its stdio and the channel, this dispatcher
    builds the worker in the current process from a factory and drives
    it directly against the channel.

    Used by stdio-only worker entrypoints (container workers, in-pod
    component workers) composed with ``IpcStdioListener``:

        channel = IpcStdioChannel(create_stdio_pipe_stream())
        listener = IpcStdioListener(channel)
        dispatcher = IpcStdioDispatcher(listener, worker_factory)
        asyncio.run(dispatcher.serve())

    The optional ``start_message`` lets callers that already consumed
    the START frame via another path (e.g. machine-worker's
    ``os.execv`` replay) skip the read-from-channel step.
    """
    def __init__(
        self,
        listener: IpcChannelListener,
        worker_factory: IpcStdioWorkerFactory,
        start_message: Optional[IpcMessage] = None,
    ) -> None:
        self.listener: IpcChannelListener = listener
        self.worker_factory: IpcStdioWorkerFactory = worker_factory
        self.start_message: Optional[IpcMessage] = start_message

    async def serve(self) -> None:
        """Accept the single channel from ``listener``, perform the START
        handshake (unless pre-supplied), build the worker, and drive it
        until the channel reports EOF."""
        async def _run_session(channel: IpcChannel) -> None:
            # Invariant: the paired listener produces an IpcStdioChannel —
            # the factory signature still takes BinaryIO handles, so we
            # read them off the concrete channel.
            if not isinstance(channel, IpcStdioChannel):
                raise RuntimeError(
                    f"IpcStdioDispatcher requires IpcStdioChannel; got: {type(channel).__name__}"
                )

            start_message = self.start_message

            if start_message is None:
                frame = await channel.recv()

                if frame is None:
                    raise RuntimeError("Expected IPC message, got EOF")

                start_message = IpcMessage.deserialize(frame)

            if start_message.type != IpcMessageType.START:
                raise RuntimeError(
                    f"Expected first IPC message of type 'start', got: {start_message.type!r}"
                )

            worker = self.worker_factory(start_message, channel)
            await worker.run()

        await self.listener.serve(_run_session)
