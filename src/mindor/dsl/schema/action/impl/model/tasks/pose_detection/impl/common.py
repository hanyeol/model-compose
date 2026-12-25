from typing import Literal, Optional, Tuple, Union, List
from pydantic import BaseModel, Field
from mindor.dsl.schema.common.color import Color
from ...common import CommonModelActionConfig

class CommonPoseDetectionParamsConfig(BaseModel):
    min_confidence: Union[float, str] = Field(default=0.5, description="Minimum confidence a returned detection must reach.")
    min_presence_confidence: Union[float, str] = Field(default=0.5, description="Minimum presence confidence a keypoint must reach.")
    min_tracking_confidence: Union[float, str] = Field(default=0.5, description="Minimum tracking confidence in video mode.")
    crop_margin_ratio: Union[float, str] = Field(default=0.0, description="Margin added around each returned crop image, as a ratio of the box's own width/height.")

class CommonPoseDetectionModelActionConfig(CommonModelActionConfig):
    image: Union[str, List[str]] = Field(..., description="Input image or list of images to detect poses in.")
    max_detection_count: Union[int, str] = Field(default=1, description="Maximum number of poses returned per image.")
    skeleton_format: Union[Literal[ "natural", "openpose" ], str] = Field(default="natural", description="Skeleton topology shared by keypoints and the rendered skeleton image.")
    return_image: Union[bool, str] = Field(default=False, description="Whether each pose's cropped image (grown by 'params.crop_margin_ratio') is included in the result.")
    return_keypoints: Union[bool, str] = Field(default=True, description="Whether 2D keypoints are included in the result.")
    return_keypoints_3d: Union[bool, str] = Field(default=False, description="Whether 3D world keypoints (meters, hip-centered) are included in the result.")
    return_segmentation_mask: Union[bool, str] = Field(default=False, description="Whether the per-pose segmentation mask is included in the result.")
    return_skeleton_image: Union[bool, str] = Field(default=False, description="Whether a rendered per-pose skeleton image is included in the result.")
    skeleton_background: Optional[Union[Color, str]] = Field(default=None, description="Skeleton canvas background: None yields a transparent RGBA PNG; a color (e.g. '#000000') flattens to that solid RGB fill.")
    batch_size: Union[int, str] = Field(default=1, description="Number of input images processed per batch.")
    params: CommonPoseDetectionParamsConfig = Field(default_factory=CommonPoseDetectionParamsConfig, description="Detection confidence thresholds applied to the pose detector.")
