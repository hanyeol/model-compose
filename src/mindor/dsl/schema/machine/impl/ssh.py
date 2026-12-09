from typing import Literal, Optional
from pydantic import Field
from .common import MachineType, CommonMachineConfig

class SshMachineConfig(CommonMachineConfig):
    """A machine reachable over SSH (named under `machines:` or inlined under `remote.machine`)."""
    type: Literal[MachineType.SSH]
    host: str = Field(..., description="Remote host name or IP address.")
    user: Optional[str] = Field(default=None, description="Login user on the remote host.")
    port: int = Field(default=22, description="SSH port on the remote host.")
    key: Optional[str] = Field(default=None, description="Path to the private key used for authentication; falls back to the SSH agent when unset.")
    key_passphrase: Optional[str] = Field(default=None, description="Passphrase for the private key, when the key is encrypted.")
    password: Optional[str] = Field(default=None, description="Password used for authentication; prefer key-based auth when possible.")
    strict_host_key: bool = Field(default=True, description="Verify this host's key against known_hosts; disable only in trusted networks.")
    known_hosts: Optional[str] = Field(default=None, description="Path to a known_hosts file; defaults to ~/.ssh/known_hosts.")
    working_dir: Optional[str] = Field(default=None, description="Base directory on the remote host used for provisioning and caches.")
