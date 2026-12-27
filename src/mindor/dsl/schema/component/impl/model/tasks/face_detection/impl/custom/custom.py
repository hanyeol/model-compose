from typing import Union, Annotated
from pydantic import Field
from .blazeface import BlazeFaceFaceDetectionModelComponentConfig
from .insightface import InsightfaceFaceDetectionModelComponentConfig
from .yolo import YoloFaceDetectionModelComponentConfig

CustomFaceDetectionModelComponentConfig = Annotated[
    Union[
        BlazeFaceFaceDetectionModelComponentConfig,
        InsightfaceFaceDetectionModelComponentConfig,
        YoloFaceDetectionModelComponentConfig,
    ],
    Field(discriminator="family")
]
