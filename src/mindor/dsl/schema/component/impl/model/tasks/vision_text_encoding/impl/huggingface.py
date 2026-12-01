from typing import Literal, List, Optional, Union, Annotated
from enum import Enum
from pydantic import Field
from mindor.dsl.schema.action import (
    QwenImageHuggingfaceVisionTextEncodingModelActionConfig,
    QwenImageEditHuggingfaceVisionTextEncodingModelActionConfig,
    MinimaxH3HuggingfaceVisionTextEncodingModelActionConfig,
)
from .common import CommonVisionTextEncodingModelComponentConfig
from ...common import ModelDriverType

class HuggingfaceVisionTextEncodingModelArchitecture(str, Enum):
    QWEN_IMAGE       = "qwen-image"
    QWEN_IMAGE_EDIT  = "qwen-image-edit"
    MINIMAX_H3       = "minimax-h3"

class CommonHuggingfaceVisionTextEncodingModelComponentConfig(CommonVisionTextEncodingModelComponentConfig):
    driver: Literal[ModelDriverType.HUGGINGFACE]

class QwenImageHuggingfaceVisionTextEncodingModelComponentConfig(CommonHuggingfaceVisionTextEncodingModelComponentConfig):
    architecture: Literal[HuggingfaceVisionTextEncodingModelArchitecture.QWEN_IMAGE]
    prompt_template: Optional[str] = Field(default=None, description="Chat template wrapping each prompt before tokenization; unset uses the Qwen-Image pipeline's default template.")
    prompt_template_start_index: Optional[int] = Field(default=None, description="Number of leading template tokens dropped from the hidden states; unset uses the Qwen-Image pipeline's default.")
    actions: List[QwenImageHuggingfaceVisionTextEncodingModelActionConfig] = Field(default_factory=list, description="Actions this vision-text encoding component exposes to workflows.")

class QwenImageEditHuggingfaceVisionTextEncodingModelComponentConfig(CommonHuggingfaceVisionTextEncodingModelComponentConfig):
    architecture: Literal[HuggingfaceVisionTextEncodingModelArchitecture.QWEN_IMAGE_EDIT]
    prompt_template: Optional[str] = Field(default=None, description="Chat template wrapping each prompt before tokenization; unset uses the Qwen-Image-Edit pipeline's default template with the vision block.")
    prompt_template_start_index: Optional[int] = Field(default=None, description="Number of leading template tokens dropped from the hidden states; unset uses the Qwen-Image-Edit pipeline's default.")
    actions: List[QwenImageEditHuggingfaceVisionTextEncodingModelActionConfig] = Field(default_factory=list, description="Actions this vision-text encoding component exposes to workflows.")

class MinimaxH3HuggingfaceVisionTextEncodingModelComponentConfig(CommonHuggingfaceVisionTextEncodingModelComponentConfig):
    architecture: Literal[HuggingfaceVisionTextEncodingModelArchitecture.MINIMAX_H3]
    actions: List[MinimaxH3HuggingfaceVisionTextEncodingModelActionConfig] = Field(default_factory=list, description="Actions this vision-text encoding component exposes to workflows.")

HuggingfaceVisionTextEncodingModelComponentConfig = Annotated[
    Union[
        QwenImageHuggingfaceVisionTextEncodingModelComponentConfig,
        QwenImageEditHuggingfaceVisionTextEncodingModelComponentConfig,
        MinimaxH3HuggingfaceVisionTextEncodingModelComponentConfig,
    ],
    Field(discriminator="architecture")
]
