from typing import Union
from .impl import *

ObjectDetectionModelActionConfig = Union[
    HuggingfaceObjectDetectionModelActionConfig,
    CustomObjectDetectionModelActionConfig,
]
