from typing import Union
from pydantic import Field
from .common import CommonHuggingfaceVisionTextEncodingModelActionConfig, CommonHuggingfaceVisionTextEncodingParamsConfig

class MinimaxH3HuggingfaceVisionTextEncodingParamsConfig(CommonHuggingfaceVisionTextEncodingParamsConfig):
    max_sequence_length: Union[int, str] = Field(default=512, description="Maximum number of prompt tokens the presentation is truncated to.")
    text_encoder_layer: Union[int, str] = Field(default=50, description="Decoder-layer index whose hidden state conditions the transformer; MiniMax-H3 reads the 50th layer.")
    text_tag: Union[int, str] = Field(default=0, description="Per-row modality tag emitted for text rows of the presentation.")
    image_tag: Union[int, str] = Field(default=1, description="Per-row modality tag emitted for reference-image rows of the presentation.")

class MinimaxH3HuggingfaceVisionTextEncodingModelActionConfig(CommonHuggingfaceVisionTextEncodingModelActionConfig):
    params: MinimaxH3HuggingfaceVisionTextEncodingParamsConfig = Field(default_factory=MinimaxH3HuggingfaceVisionTextEncodingParamsConfig, description="MiniMax-H3 text encoding parameters.")
