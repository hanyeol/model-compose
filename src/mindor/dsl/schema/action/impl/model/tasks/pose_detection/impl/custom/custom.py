from typing import Union
from .blazepose import BlazePosePoseDetectionModelActionConfig
from .yolo import YoloPoseDetectionModelActionConfig

CustomPoseDetectionModelActionConfig = Union[
    BlazePosePoseDetectionModelActionConfig,
    YoloPoseDetectionModelActionConfig,
]
