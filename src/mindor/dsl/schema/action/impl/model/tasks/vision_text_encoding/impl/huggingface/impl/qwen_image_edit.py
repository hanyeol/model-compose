from typing import Union, Optional, List
from pydantic import Field
from .common import CommonHuggingfaceVisionTextEncodingModelActionConfig, CommonHuggingfaceVisionTextEncodingParamsConfig

class QwenImageEditHuggingfaceVisionTextEncodingParamsConfig(CommonHuggingfaceVisionTextEncodingParamsConfig):
    max_sequence_length: Union[int, str] = Field(default=1024, description="Maximum number of prompt tokens the pipeline reads; longer prompts are truncated.")

class QwenImageEditHuggingfaceVisionTextEncodingModelActionConfig(CommonHuggingfaceVisionTextEncodingModelActionConfig):
    images: Union[str, List[str], List[List[str]]] = Field(..., description="Reference image(s) encoded alongside each prompt; required for Qwen-Image-Edit because the template embeds an image slot.")
    negative_prompt: Optional[Union[str, List[str]]] = Field(default=None, description="Negative prompt or prompts to encode alongside each positive text.")
    params: QwenImageEditHuggingfaceVisionTextEncodingParamsConfig = Field(default_factory=QwenImageEditHuggingfaceVisionTextEncodingParamsConfig, description="Qwen-Image-Edit text encoding parameters.")
