from typing import Literal, Optional
from pydantic import Field
from .common import MachineType
from .managed import ManagedMachineConfig

class VastaiMachineConfig(ManagedMachineConfig):
    """A named Vast.ai instance that components can target by machine ID."""
    type: Literal[MachineType.VASTAI]

    api_key: str = Field(..., description="Vast.ai API key used to authenticate against the Vast.ai control plane.")

    # Instance spec
    gpu_type: str = Field(..., description="Vast.ai GPU catalog identifier (e.g., 'H100 SXM').")
    gpu_count: int = Field(default=1, description="Number of GPUs to attach to the instance.")
    cloud_type: Literal[ "DATACENTER", "VERIFIED", "UNVERIFIED", "ALL" ] = Field(default="VERIFIED", description="Vast.ai host tier used to allocate the instance.")
    max_price: Optional[float] = Field(default=None, description="Maximum acceptable hourly price in USD; offers above this are filtered out.")

    # Image
    image: Optional[str] = Field(default=None, description="Container image reference for the instance; defaults to the component standard CUDA image.")

    # Storage
    network_volume_id: Optional[int] = Field(default=None, description="Vast.ai network volume ID linked into the instance for persistent model weights.")
    volume_mount_path: str = Field(default="/workspace", description="Mount path inside the instance where the network volume is attached.")
    container_disk_gb: int = Field(default=20, description="Size of the instance's ephemeral container disk, in gigabytes.")
