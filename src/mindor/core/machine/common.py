from __future__ import annotations

from abc import ABC, abstractmethod
from mindor.core.foundation.runtime.ipc_channel import IpcChannel

class CommonMachine(ABC):
    """Lifecycle contract for a remote compute target used by components.

    Exposes a provisioning lifecycle (``start`` / ``stop`` / ``remove``)
    and a per-worker IPC channel factory (``open_channel``). Callers
    program against this contract and remain agnostic of how the machine
    is backed.
    """

    machine_id: str

    def __init__(self, machine_id: str):
        self.machine_id = machine_id

    @property
    @abstractmethod
    def started(self) -> bool:
        """Whether ``start`` has completed successfully on this instance.
        Callers gate ``start`` on this; ``start`` itself assumes a fresh
        call and does not re-check."""

    @abstractmethod
    async def start(self) -> None:
        """Bring the machine into a state where ``open_channel`` can
        succeed. Callers must gate on ``started`` — invoking ``start``
        twice is not supported and may redo expensive setup work."""

    @abstractmethod
    async def open_channel(self, worker_id: str) -> IpcChannel:
        """Open a fresh IPC channel to a worker-worthy subprocess on the
        machine. Each call returns a new channel; the implementation is
        responsible for making sure a subprocess exists on the other end
        to receive the first START frame."""

    @abstractmethod
    async def stop(self) -> None:
        """Pause the machine without destroying provisioned state. For
        managed pods/instances this stops billing; for SSH hosts (not
        owned by us) this is typically a no-op aside from closing idle
        channels."""

    @abstractmethod
    async def remove(self) -> None:
        """Release the machine and drop any state we own. For managed
        pods/instances this terminates and discards the state file; for
        SSH hosts this closes the shared transport."""
