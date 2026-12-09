from typing import Optional
from pydantic import BaseModel, Field
from .types import MachineType

class CommonMachineConfig(BaseModel):
    id: Optional[str] = Field(default=None, description="ID of machine; required under the top-level `machines:` block, omitted when inlined under `remote.machine`.")
    type: MachineType = Field(..., description="Type of machine.")
