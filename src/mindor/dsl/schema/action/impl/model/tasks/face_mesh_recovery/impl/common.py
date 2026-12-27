from typing import Union
from pydantic import BaseModel, Field
from ...common import CommonModelActionConfig

class CommonFaceMeshRecoveryParamsConfig(BaseModel):
    min_confidence: Union[float, str] = Field(default=0.5, description="Minimum detector confidence a face must reach to be returned.")

class CommonFaceMeshRecoveryModelActionConfig(CommonModelActionConfig):
    return_landmarks: Union[bool, str] = Field(default=True, description="Whether 729 dense facial landmark image coordinates are included in the result.")
    return_landmark_sigmas: Union[bool, str] = Field(default=False, description="Whether per-landmark predicted uncertainty is included in the result.")
    return_mesh_params: Union[bool, str] = Field(default=True, description="Whether GNM mesh parameters (identity, expression, rotations, translation) are included in the result.")
    return_bounding_box: Union[bool, str] = Field(default=True, description="Whether the detected face region used for cropping is included in the result.")
    batch_size: Union[int, str] = Field(default=1, description="Number of inputs processed per batch.")
    params: CommonFaceMeshRecoveryParamsConfig = Field(default_factory=CommonFaceMeshRecoveryParamsConfig, description="Shared face-mesh-recovery parameters.")
