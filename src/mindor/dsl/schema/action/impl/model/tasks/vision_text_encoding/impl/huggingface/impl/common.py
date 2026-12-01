from typing import Union, Optional
from pydantic import BaseModel, Field
from ...common import CommonVisionTextEncodingModelActionConfig

class CommonHuggingfaceVisionTextEncodingParamsConfig(BaseModel):
    add_special_tokens: Union[bool, str] = Field(default=False, description="Whether the tokenizer inserts BOS/EOS markers around the input.")
    max_length: Optional[Union[int, str]] = Field(default=None, description="Maximum number of tokens accepted per input prompt; unset uses the tokenizer's default.")

class CommonHuggingfaceVisionTextEncodingModelActionConfig(CommonVisionTextEncodingModelActionConfig):
    params: CommonHuggingfaceVisionTextEncodingParamsConfig = Field(default_factory=CommonHuggingfaceVisionTextEncodingParamsConfig, description="Architecture-specific vision-text encoding parameters.")
