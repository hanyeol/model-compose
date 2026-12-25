from typing import Union, Optional, List
from pydantic import BaseModel, Field
from ...common import CommonModelActionConfig

class CommonFaceDetectionParamsConfig(BaseModel):
    min_confidence: Union[float, str] = Field(default=0.5, description="Minimum detection confidence a face must reach, from 0.0 to 1.0.")
    crop_margin_ratio: Union[float, str] = Field(default=0.0, description="Margin added around each returned crop image, as a ratio of the box's own width/height.")

class CommonFaceDetectionModelActionConfig(CommonModelActionConfig):
    image: Union[str, List[str]] = Field(..., description="Input image or list of images to detect faces in.")
    max_detection_count: Union[int, str] = Field(default=0, description="Maximum number of faces returned per image; 0 means unbounded.")
    return_image: Union[bool, str] = Field(default=False, description="Whether each face's cropped image (grown by 'params.crop_margin_ratio') is included in the result.")
    return_embedding: Union[bool, str] = Field(default=False, description="Whether each face's L2-normalized identity embedding is included in the result.")
    return_landmarks: Union[bool, str] = Field(default=False, description="Whether facial landmarks are included in the result when the driver supports them.")
    batch_size: Union[int, str] = Field(default=1, description="Number of input images processed per batch.")
    params: CommonFaceDetectionParamsConfig = Field(default_factory=CommonFaceDetectionParamsConfig, description="Detection thresholds and options applied to the face detector.")
