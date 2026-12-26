from typing import Union, List
from pydantic import Field
from .common import CommonObjectDetectionModelActionConfig, CommonObjectDetectionParamsConfig

class CommonHuggingfaceObjectDetectionParamsConfig(CommonObjectDetectionParamsConfig):
    text_threshold: Union[float, str] = Field(default=0.25, description="Token-probability threshold for grounded label matching (Grounding DINO only).")

class HuggingfaceObjectDetectionModelActionConfig(CommonObjectDetectionModelActionConfig):
    labels: Union[List[str], str] = Field(..., description="Free-text label queries the open-vocabulary detector searches for.")
    params: CommonHuggingfaceObjectDetectionParamsConfig = Field(default_factory=CommonHuggingfaceObjectDetectionParamsConfig, description="Detection thresholds and NMS options applied to the detector.")
