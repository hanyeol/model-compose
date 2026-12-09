from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional, Dict
from mindor.dsl.schema.runtime import RemoteTransportConfig
from mindor.core.runtime.shell import CommonShell

class CommonRuntimeTransport(ABC):
    """Contract for the transport that a remote-capable runtime uses to drive
    a worker on another host.

    Concrete transports wrap a protocol-specific client (SSH, future RunPod
    proxy, Vast.ai, etc.) and expose a protocol-agnostic surface the runtime
    layer can program against: open a connection, inspect the remote shell
    dialect, run ad-hoc commands, evaluate python expressions, resolve
    remote paths, and open an IPC-capable channel for the worker.

    ``open_channel`` returns a transport-native channel object whose only
    required surface is ``async send(bytes)``, ``async recv() ->
    Optional[bytes]``, and ``close()`` — callers program against that
    duck-typed contract rather than a shared base class.
    """
    def __init__(self, config: RemoteTransportConfig):
        self.config: RemoteTransportConfig = config

    @property
    @abstractmethod
    def host(self) -> str:
        """Human-readable identifier of the remote target, used only for log
        lines. SSH surfaces its configured hostname; other transports return
        whatever best labels their endpoint (pod id, instance id, etc.)."""
        pass

    @property
    @abstractmethod
    def working_dir(self) -> Optional[str]:
        """Resolved absolute working directory on the remote side, or
        ``None`` when the transport has no notion of one."""
        pass

    @abstractmethod
    async def connect(self) -> None:
        """Establish the underlying connection and resolve any state
        downstream calls need (``working_dir``, auth handshake, etc.)."""
        pass

    @abstractmethod
    async def close(self) -> None:
        """Tear down the underlying connection. Idempotent."""
        pass

    @abstractmethod
    async def resolve_remote_shell(self) -> CommonShell:
        """Pick the shell dialect to use for command formatting on the
        remote side (POSIX vs PowerShell)."""
        pass

    @abstractmethod
    async def resolve_remote_path(self, path: str) -> str:
        """Expand ``~`` and canonicalize ``path`` against the remote
        filesystem."""
        pass

    @abstractmethod
    async def run_command(
        self,
        command: str,
        working_dir: Optional[str] = None,
        timeout: float = 10.0,
    ) -> str:
        """Run ``command`` under the remote user's interactive shell and
        return its stdout."""
        pass

    @abstractmethod
    async def evaluate_python_expression(
        self,
        executable: str,
        expression: str,
        working_dir: Optional[str] = None,
        timeout: float = 10.0,
    ) -> str:
        """Evaluate ``expression`` in a remote python interpreter and return
        ``str()`` of the result."""
        pass

    @abstractmethod
    async def open_channel(
        self,
        command: str,
        env: Optional[Dict[str, str]] = None,
    ) -> Any:
        """Launch ``command`` on the remote side and return a transport-
        native IPC channel wired to its stdin/stdout.

        The returned object must support ``async send(bytes) -> None``,
        ``async recv() -> Optional[bytes]`` and ``close() -> None``."""
        pass
