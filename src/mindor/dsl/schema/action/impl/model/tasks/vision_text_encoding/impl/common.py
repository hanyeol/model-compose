from typing import Union, Optional, List, Any
from pydantic import BaseModel, Field
from ...common import CommonModelActionConfig

class CommonVisionTextEncodingParamsConfig(BaseModel):
    pass

class CommonVisionTextEncodingModelActionConfig(CommonModelActionConfig):
    text: Union[str, List[str]] = Field(..., description="Input text or list of texts to encode.")
    images: Optional[Union[str, List[str], List[List[str]]]] = Field(default=None, description="Reference image(s) accompanying each prompt; a list per prompt for multi-image inputs.")
    frames: Optional[Union[Any, List[Any], List[List[Any]]]] = Field(default=None, description="Reference video frames accompanying each prompt; outer list is per prompt, inner list is the frame sequence (sampled by the caller, e.g. 2 fps for R2V).")
    batch_size: Union[int, str] = Field(default=1, description="Number of inputs processed per batch.")
    params: CommonVisionTextEncodingParamsConfig = Field(..., description="Architecture-specific vision-text encoding parameters.")
