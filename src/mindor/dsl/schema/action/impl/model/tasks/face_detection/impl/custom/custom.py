from typing import Union
from .blazeface import BlazeFaceFaceDetectionModelActionConfig
from .insightface import InsightfaceFaceDetectionModelActionConfig
from .yolo import YoloFaceDetectionModelActionConfig

CustomFaceDetectionModelActionConfig = Union[
    BlazeFaceFaceDetectionModelActionConfig,
    InsightfaceFaceDetectionModelActionConfig,
    YoloFaceDetectionModelActionConfig,
]
