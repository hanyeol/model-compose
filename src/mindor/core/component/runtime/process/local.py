from __future__ import annotations

from typing import Optional
from mindor.dsl.schema.component import ComponentConfig
from mindor.core.component.base import ComponentGlobalConfigs
from mindor.core.component.runtime.common import ComponentRuntimeProxy, ComponentRuntimeWorker
from mindor.core.foundation.runtime.ipc_queue_channel import IpcQueueChannel
from mindor.core.logger import logging
import asyncio, multiprocessing

# Match the spawn context used by LocalProcessRuntime so queue handles are picklable
# by the child (fork-context queues cannot be handed to a spawn-context child).
Queue = multiprocessing.get_context("spawn").Queue

class ComponentLocalProcessRuntimeWorker(ComponentRuntimeWorker):
    """Local worker: runs inside a spawn-context subprocess and bridges
    IPC over a ``multiprocessing.Queue`` pair (wrapped as an
    ``IpcQueueChannel``)."""
    async def _start(self) -> None:
        await super()._start()

        logging.info("process: component '%s' started in subprocess", self.worker_id)

class ComponentLocalProcessRuntimeProxy(ComponentRuntimeProxy):
    """``IpcQueueChannel``-based IPC proxy for a spawn-context subprocess."""
    channel: IpcQueueChannel

    async def _stop(self) -> None:
        # Wake the executor thread parked in `_recv_message` so the response
        # task super()._stop() waits on can drain. ``IpcQueueChannel.close``
        # pushes a ``None`` sentinel into our in-queue (= response_queue).
        await self.channel.close()

        await super()._stop()

    async def _send_start_message(self) -> None:
        # multiprocessing `spawn` pickled the component config into the
        # worker's args; no START message on the wire.
        pass

    async def _send_message(self, message: bytes) -> None:
        await self.channel.send(message)

    async def _recv_message(self) -> Optional[bytes]:
        return await self.channel.recv()

def run_local_worker(
    worker_id: str,
    component_config: ComponentConfig,
    global_configs: ComponentGlobalConfigs,
    request_queue: Queue,
    response_queue: Queue,
) -> None:
    """Local subprocess entry point. Top-level so it can be pickled for `spawn` start."""
    worker = ComponentLocalProcessRuntimeWorker(
        worker_id,
        component_config,
        global_configs,
        IpcQueueChannel(in_queue=request_queue, out_queue=response_queue),
    )

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    try:
        loop.run_until_complete(worker.run())
    except KeyboardInterrupt:
        pass
    finally:
        loop.close()
