from typing import Union, List
from pydantic import Field
from ..common import CommonHumanMeshRecoveryParamsConfig, CommonHumanMeshRecoveryModelActionConfig

class GemXHumanMeshRecoveryParamsConfig(CommonHumanMeshRecoveryParamsConfig):
    rescale_factor: Union[float, str] = Field(default=1.2, description="Bounding-box enlargement applied to the square person crop before feeding the pose head.")

class GemXHumanMeshRecoveryModelActionConfig(CommonHumanMeshRecoveryModelActionConfig):
    image: Union[str, List[str]] = Field(..., description="Input image or list of images to recover body meshes from.")
    max_person_count: Union[int, str] = Field(default=1, description="Maximum number of people recovered per image.")
    params: GemXHumanMeshRecoveryParamsConfig = Field(default_factory=GemXHumanMeshRecoveryParamsConfig, description="GEM-X recovery parameters.")
