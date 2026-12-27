from typing import Union
from .insightface import InsightfaceFaceTrackingModelActionConfig
from .yolo import YoloFaceTrackingModelActionConfig

CustomFaceTrackingModelActionConfig = Union[
    InsightfaceFaceTrackingModelActionConfig,
    YoloFaceTrackingModelActionConfig,
]
