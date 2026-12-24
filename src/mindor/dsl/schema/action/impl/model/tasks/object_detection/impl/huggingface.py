from typing import Union, List
from pydantic import Field
from .common import CommonObjectDetectionModelActionConfig

class HuggingfaceObjectDetectionModelActionConfig(CommonObjectDetectionModelActionConfig):
    labels: Union[List[str], str] = Field(..., description="Free-text label queries the open-vocabulary detector searches for.")
