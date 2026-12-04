from __future__ import annotations

from typing import Union, Literal, List, Annotated
from pydantic import Field
from ..common import (
    ImageGenerationActionMethod,
    CommonImageGenerationModelGenerateActionConfig,
    CommonImageGenerationModelEditActionConfig,
    CommonImageGenerationModelDecomposeActionConfig,
    CommonImageGenerationParamsConfig,
)

class MingImageImageGenerationParamsConfig(CommonImageGenerationParamsConfig):
    inference_steps: Union[int, str] = Field(default=12, description="Number of denoising steps; the Design checkpoint is tuned for 12.")
    guidance_scale: Union[float, str] = Field(default=1.0, description="Classifier-free guidance scale; the Design checkpoint is guidance-distilled, so values above 1.0 rarely help.")

class MingImageImageGenerationDecomposeParamsConfig(MingImageImageGenerationParamsConfig):
    num_layers: Union[int, str] = Field(default=1, description="Number of decomposed layers returned alongside the base image.")

class MingImageImageGenerationModelGenerateActionConfig(CommonImageGenerationModelGenerateActionConfig):
    method: Literal[ImageGenerationActionMethod.GENERATE] = Field(default=ImageGenerationActionMethod.GENERATE)
    params: MingImageImageGenerationParamsConfig = Field(default_factory=MingImageImageGenerationParamsConfig, description="Ming-Image image generation parameters.")

class MingImageImageGenerationModelEditActionConfig(CommonImageGenerationModelEditActionConfig):
    method: Literal[ImageGenerationActionMethod.EDIT] = Field(default=ImageGenerationActionMethod.EDIT)
    image: Union[str, List[str]] = Field(..., description="Reference image or images used as the editing target; Ming-Image consumes one reference per request.")
    params: MingImageImageGenerationParamsConfig = Field(default_factory=MingImageImageGenerationParamsConfig, description="Ming-Image image editing parameters.")

class MingImageImageGenerationModelDecomposeActionConfig(CommonImageGenerationModelDecomposeActionConfig):
    method: Literal[ImageGenerationActionMethod.DECOMPOSE] = Field(default=ImageGenerationActionMethod.DECOMPOSE)
    image: Union[str, List[str]] = Field(..., description="Reference image or images whose layers are decomposed; the base image is returned first followed by each extracted layer.")
    params: MingImageImageGenerationDecomposeParamsConfig = Field(default_factory=MingImageImageGenerationDecomposeParamsConfig, description="Ming-Image layer decomposition parameters.")

MingImageImageGenerationModelActionConfig = Annotated[
    Union[
        MingImageImageGenerationModelGenerateActionConfig,
        MingImageImageGenerationModelEditActionConfig,
        MingImageImageGenerationModelDecomposeActionConfig,
    ],
    Field(discriminator="method")
]
