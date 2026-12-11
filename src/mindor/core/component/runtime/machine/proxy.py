from __future__ import annotations

from typing import Optional
from mindor.core.component.runtime.common import ComponentRuntimeProxy
from mindor.core.foundation.runtime.ipc_channel import IpcChannel

class ComponentMachineProxy(ComponentRuntimeProxy):
    """Host-side IPC proxy for a subprocess spawned by the in-machine
    dispatcher.

    The actual transport depends on the machine type: cloud pods return an
    ``IpcWebSocketTransport`` (WS tunnel to the dispatcher) while SSH hosts
    return an ``IpcSshChannel`` (exec session). Both satisfy the
    ``IpcChannel`` contract — send/recv forward directly."""
    channel: IpcChannel

    @classmethod
    def worker_module(cls) -> str:
        return "mindor.core.component.runtime.machine.worker"

    async def _send_message(self, message: bytes) -> None:
        await self.channel.send(message)

    async def _recv_message(self) -> Optional[bytes]:
        return await self.channel.recv()
