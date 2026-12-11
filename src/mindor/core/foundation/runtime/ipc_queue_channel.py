from __future__ import annotations

from typing import Any, Optional
from mindor.core.foundation.runtime.ipc_channel import IpcChannel
import asyncio

class IpcQueueChannel(IpcChannel):
    """``IpcChannel`` adapter over a pair of blocking ``multiprocessing.Queue``.

    Used by the local-process worker where parent and child share two
    spawn-context queues — one direction each. ``in_queue`` is read for
    incoming frames, ``out_queue`` is written to for outgoing frames;
    which queue is which flips between the parent and child sides.

    Queue lifecycle is owned by the parent that created them, so
    ``close`` does not destroy them — it only pushes a ``None`` sentinel
    into ``in_queue`` so any blocking ``recv`` wakes up and observes EOF.
    ``multiprocessing.Queue`` has no native EOF signal; the sentinel is
    how both the parent-side ``_stop`` path and the subprocess-exit
    callback propagate "no more frames" to the reader.
    """
    def __init__(self, in_queue: Any, out_queue: Any) -> None:
        self._in_queue: Any = in_queue
        self._out_queue: Any = out_queue

    async def send(self, data: bytes) -> None:
        await asyncio.get_event_loop().run_in_executor(None, self._out_queue.put, data)

    async def recv(self) -> Optional[bytes]:
        return await asyncio.get_event_loop().run_in_executor(None, self._in_queue.get)

    async def close(self) -> None:
        await asyncio.get_event_loop().run_in_executor(None, self._in_queue.put, None)
