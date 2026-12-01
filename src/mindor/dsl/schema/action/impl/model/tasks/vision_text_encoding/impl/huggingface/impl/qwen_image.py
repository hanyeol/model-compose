from typing import Union, Optional, List
from pydantic import Field
from .common import CommonHuggingfaceVisionTextEncodingModelActionConfig, CommonHuggingfaceVisionTextEncodingParamsConfig

class QwenImageHuggingfaceVisionTextEncodingParamsConfig(CommonHuggingfaceVisionTextEncodingParamsConfig):
    max_sequence_length: Union[int, str] = Field(default=1024, description="Maximum number of prompt tokens the pipeline reads; longer prompts are truncated.")

class QwenImageHuggingfaceVisionTextEncodingModelActionConfig(CommonHuggingfaceVisionTextEncodingModelActionConfig):
    negative_prompt: Optional[Union[str, List[str]]] = Field(default=None, description="Negative prompt or prompts to encode alongside each positive text.")
    params: QwenImageHuggingfaceVisionTextEncodingParamsConfig = Field(default_factory=QwenImageHuggingfaceVisionTextEncodingParamsConfig, description="Qwen-Image text encoding parameters.")
