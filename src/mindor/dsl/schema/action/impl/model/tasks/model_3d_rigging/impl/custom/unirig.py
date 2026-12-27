from typing import Union
from pydantic import Field
from ..common import CommonModel3DRiggingParamsConfig, CommonModel3DRiggingModelActionConfig

class UniRigModel3DRiggingParamsConfig(CommonModel3DRiggingParamsConfig):
    pass

class UniRigModel3DRiggingModelActionConfig(CommonModel3DRiggingModelActionConfig):
    return_mesh: Union[bool, str] = Field(default=True, description="Include the fully rigged mesh GLB in the result.")
    return_skeleton: Union[bool, str] = Field(default=False, description="Include the skeleton-only FBX in the result.")
    return_skin: Union[bool, str] = Field(default=False, description="Include the skin-weighted mesh FBX in the result.")
    params: UniRigModel3DRiggingParamsConfig = Field(default_factory=UniRigModel3DRiggingParamsConfig, description="UniRig rigging parameters.")
