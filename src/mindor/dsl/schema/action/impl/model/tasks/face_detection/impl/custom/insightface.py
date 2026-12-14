from typing import Union, Tuple, List
from pydantic import Field
from ..common import CommonFaceDetectionModelActionConfig, CommonFaceDetectionParamsConfig

class InsightfaceFaceDetectionParamsConfig(CommonFaceDetectionParamsConfig):
    detection_size: Union[Tuple[int, int], List[Union[int, str]], str] = Field(default=(640, 640), description="Detector input resolution as (width, height) in pixels.")

class InsightfaceFaceDetectionModelActionConfig(CommonFaceDetectionModelActionConfig):
    return_gender_age: Union[bool, str] = Field(default=False, description="Whether gender and age predictions are included in the result.")
    normalize_embeddings: Union[bool, str] = Field(default=True, description="Whether the returned embedding is L2-normalized; false returns the raw recognition vector.")
    params: InsightfaceFaceDetectionParamsConfig = Field(default_factory=InsightfaceFaceDetectionParamsConfig, description="Insightface-specific face detection parameters.")
