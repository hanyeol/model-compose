from mindor.dsl.schema.machine import SshMachineConfig
from mindor.dsl.schema.runtime import RemoteTransportConfig
from .common import CommonRuntimeTransport
from .ssh import SshRuntimeTransport

def create_runtime_transport(transport: RemoteTransportConfig) -> CommonRuntimeTransport:
    """Resolve a transport config to a live transport.

    Dispatch is by machine type; the ``remote``-capable runtimes themselves
    program against ``CommonRuntimeTransport`` and do not change when a new
    machine type adds a branch here.
    """
    machine = transport.machine

    if isinstance(machine, SshMachineConfig):
        return SshRuntimeTransport(transport)

    raise ValueError(f"Unsupported machine type for runtime transport: {type(machine).__name__}")
