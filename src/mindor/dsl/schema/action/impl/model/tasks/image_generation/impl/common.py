from typing import Union, Optional, List
from enum import Enum
from pydantic import BaseModel, Field
from ...common import CommonModelActionConfig

class ImageGenerationActionMethod(str, Enum):
    GENERATE  = "generate"
    EDIT      = "edit"
    INPAINT   = "inpaint"
    OUTPAINT  = "outpaint"
    DECOMPOSE = "decompose"

class CommonImageGenerationParamsConfig(BaseModel):
    pass

class CommonImageGenerationModelGenerateActionConfig(CommonModelActionConfig):
    method: ImageGenerationActionMethod = Field(default=ImageGenerationActionMethod.GENERATE, description="Image generation operation this action performs.")
    prompt: Union[str, List[str]] = Field(..., description="Text prompt or prompts describing the image to generate.")
    width: Union[int, str] = Field(default=1024, description="Output image width in pixels.")
    height: Union[int, str] = Field(default=1024, description="Output image height in pixels.")
    num_return_images: Union[int, str] = Field(default=1, description="Number of images returned per input prompt.")
    seed: Optional[Union[int, str]] = Field(default=None, description="Random seed used to make generation deterministic.")
    batch_size: Union[int, str] = Field(default=1, description="Number of images generated simultaneously per batch.")
    params: CommonImageGenerationParamsConfig = Field(..., description="Model-specific image generation parameters.")

class CommonImageGenerationModelEditActionConfig(CommonImageGenerationModelGenerateActionConfig):
    image: Union[str, List[str]] = Field(..., description="Reference image or images used as the editing target.")

class CommonImageGenerationModelInpaintActionConfig(CommonImageGenerationModelGenerateActionConfig):
    image: Union[str, List[str]] = Field(..., description="Input image or images to inpaint.")
    mask_image: Union[str, List[str]] = Field(..., description="Mask image where white pixels mark the region to inpaint and black pixels are preserved.")

class CommonImageGenerationModelDecomposeActionConfig(CommonImageGenerationModelGenerateActionConfig):
    pass
