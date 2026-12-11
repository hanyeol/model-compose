from typing import Union, Literal, Optional
from pydantic import Field
from .common import MachineType, CommonMachineConfig

class GenericMachineConfig(CommonMachineConfig):
    """A user-provided machine reached over SSH.

    Peers with cloud-managed machine types (RunPod, Vast.ai) under the
    top-level `machines:` block, but carries no provider API — the host
    is addressed directly via SSH."""
    type: Literal[MachineType.GENERIC]

    # Connection
    host: str = Field(..., description="Remote host name or IP address.")
    user: Optional[str] = Field(default=None, description="Login user on the remote host.")
    port: int = Field(default=22, description="SSH port on the remote host.")
    key: Optional[str] = Field(default=None, description="Path to the private key used for authentication; falls back to the SSH agent when unset.")
    key_passphrase: Optional[str] = Field(default=None, description="Passphrase for the private key, when the key is encrypted.")
    password: Optional[str] = Field(default=None, description="Password used for authentication; prefer key-based auth when possible.")
    strict_host_key: bool = Field(default=True, description="Verify this host's key against known_hosts; disable only in trusted networks.")
    known_hosts: Optional[str] = Field(default=None, description="Path to a known_hosts file; defaults to ~/.ssh/known_hosts.")
    working_dir: Optional[str] = Field(default=None, description="Base directory on the remote host used for provisioning and caches.")

    # IPC keepalive (SSH TCP level)
    keepalive_interval: Union[str, int, float] = Field(default="30s", description="Interval between SSH-level TCP keepalive probes; '0s' disables.")

    # Lifecycle timeouts
    start_timeout: Union[str, int, float] = Field(default="10m", description="Maximum time to wait for the remote dispatcher to accept the first connection.")
