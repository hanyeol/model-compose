from typing import Union, Optional, List
from pydantic import BaseModel, Field
from ...common import CommonModelActionConfig

class CommonModel3DRiggingParamsConfig(BaseModel):
    pass

class CommonModel3DRiggingModelActionConfig(CommonModelActionConfig):
    model_3d: Union[str, List[str]] = Field(..., description="Input 3D model file to rig (OBJ, FBX, GLB, VRM, etc.).")
    seed: Optional[Union[int, str]] = Field(default=None, description="Random seed used to make rigging reproducible.")
    batch_size: Union[int, str] = Field(default=1, description="Number of inputs processed per batch.")
    params: CommonModel3DRiggingParamsConfig = Field(default_factory=CommonModel3DRiggingParamsConfig, description="Shared model-3d-rigging parameters.")
