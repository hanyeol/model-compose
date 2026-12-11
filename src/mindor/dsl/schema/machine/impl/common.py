from typing import Optional, Dict
from pydantic import BaseModel, Field
from .types import MachineType

class CommonMachineConfig(BaseModel):
    id: Optional[str] = Field(default=None, description="ID of machine; required under the top-level `machines:` block, omitted when inlined under `runtime.remote`.")
    type: MachineType = Field(..., description="Type of machine.")

    # IPC endpoint
    worker_port: int = Field(default=8000, description="Port on the machine where the worker IPC endpoint binds.")
    environment: Optional[Dict[str, str]] = Field(default=None, description="Additional environment variables set in the machine's worker process/container.")
