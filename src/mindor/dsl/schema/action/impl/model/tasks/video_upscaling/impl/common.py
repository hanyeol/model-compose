from typing import Union, Optional, List, Any
from pydantic import BaseModel, Field
from ...common import CommonModelActionConfig

class CommonVideoUpscalingParamsConfig(BaseModel):
    num_frames: Optional[Union[int, str]] = Field(default=None, description="Number of frames to sample from the input video; defaults to using all input frames.")

class CommonVideoUpscalingModelActionConfig(CommonModelActionConfig):
    video: Optional[Union[str, List[str]]] = Field(default=None, description="Input video (path or URL) to upscale.")
    frames: Optional[Union[Any, List[Any], List[List[Any]], str]] = Field(default=None, description="Input frames to upscale; a single video's frames, a list of frames, a list of per-video frame batches, or a stream of batches.")
    width: Optional[Union[int, str]] = Field(default=None, description="Output video width; defaults to the upscaled frame width when unset.")
    height: Optional[Union[int, str]] = Field(default=None, description="Output video height; defaults to the upscaled frame height when unset.")
    frame_rate: Optional[Union[int, float, str]] = Field(default=None, description="Output video frame rate; defaults to the input clip's native fps when unset.")
    batch_size: Union[int, str] = Field(default=1, description="Number of inputs processed per batch.")
    params: CommonVideoUpscalingParamsConfig = Field(..., description="Backend-specific video upscaling parameters.")
