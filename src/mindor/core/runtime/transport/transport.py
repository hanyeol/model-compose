from mindor.dsl.schema.runtime.remote import RemoteTransportConfig, SshRemoteTransportConfig
from .common import CommonRuntimeTransport
from .ssh import SshRuntimeTransport

def create_runtime_transport(config: RemoteTransportConfig) -> CommonRuntimeTransport:
    """Resolve a declarative ``RemoteTransportConfig`` to a live transport.

    Dispatch is by concrete config class (the pydantic discriminator value
    is reflected in the runtime type), so a second transport only needs to
    add a branch here — the ``remote``-capable runtimes themselves program
    against ``CommonRuntimeTransport`` and do not change.
    """
    if isinstance(config, SshRemoteTransportConfig):
        return SshRuntimeTransport(config)

    raise ValueError(f"Unsupported remote transport type: {type(config).__name__}")
