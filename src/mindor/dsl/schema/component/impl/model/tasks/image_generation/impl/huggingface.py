from typing import Literal, List, Optional, Union, Annotated
from enum import Enum
from pydantic import Field
from mindor.dsl.schema.action import (
    SdxlHuggingfaceImageGenerationModelActionConfig,
    FluxHuggingfaceImageGenerationModelActionConfig,
    Flux2HuggingfaceImageGenerationModelActionConfig,
    Flux2KleinHuggingfaceImageGenerationModelActionConfig,
    HunyuanImageHuggingfaceImageGenerationModelActionConfig,
    QwenImageHuggingfaceImageGenerationModelActionConfig,
    QwenImageEditHuggingfaceImageGenerationModelActionConfig,
)
from mindor.dsl.schema.component.common import ComponentRunConfig
from .common import CommonImageGenerationModelComponentConfig
from ...base.diffusion import DiffusionCpuOffload, DiffusionSchedulerConfig
from ...common import ModelDriverType

class HuggingfaceImageGenerationModelArchitecture(str, Enum):
    SDXL             = "sdxl"
    FLUX             = "flux"
    FLUX_2           = "flux-2"
    FLUX_2_KLEIN     = "flux-2-klein"
    HUNYUAN_IMAGE    = "hunyuan-image"
    QWEN_IMAGE       = "qwen-image"
    QWEN_IMAGE_EDIT  = "qwen-image-edit"

class CommonHuggingfaceImageGenerationModelComponentConfig(CommonImageGenerationModelComponentConfig):
    driver: Literal[ModelDriverType.HUGGINGFACE]
    scheduler: Optional[DiffusionSchedulerConfig] = Field(default=None, description="Overrides the pipeline's default scheduler; accepts an alias or `{ type, options }`.")
    cpu_offload: Optional[DiffusionCpuOffload] = Field(default=None, description="CPU offload strategy: 'model'/'sequential' for whole pipeline, or list of submodule names for selective offload.")
    vae_tiling: bool = Field(default=False, description="Decode the VAE in tiles to reduce VRAM on smaller GPUs, at the cost of possible seam artifacts at tile boundaries.")

class SdxlHuggingfaceImageGenerationModelComponentConfig(CommonHuggingfaceImageGenerationModelComponentConfig):
    architecture: Literal[HuggingfaceImageGenerationModelArchitecture.SDXL]
    actions: List[SdxlHuggingfaceImageGenerationModelActionConfig] = Field(default_factory=list, description="Actions this image generation component exposes to workflows.")

class FluxHuggingfaceImageGenerationModelComponentConfig(CommonHuggingfaceImageGenerationModelComponentConfig):
    architecture: Literal[HuggingfaceImageGenerationModelArchitecture.FLUX]
    actions: List[FluxHuggingfaceImageGenerationModelActionConfig] = Field(default_factory=list, description="Actions this image generation component exposes to workflows.")

class Flux2HuggingfaceImageGenerationModelComponentConfig(CommonHuggingfaceImageGenerationModelComponentConfig):
    architecture: Literal[HuggingfaceImageGenerationModelArchitecture.FLUX_2]
    actions: List[Flux2HuggingfaceImageGenerationModelActionConfig] = Field(default_factory=list, description="Actions this image generation component exposes to workflows.")

class Flux2KleinHuggingfaceImageGenerationModelComponentConfig(CommonHuggingfaceImageGenerationModelComponentConfig):
    architecture: Literal[HuggingfaceImageGenerationModelArchitecture.FLUX_2_KLEIN]
    actions: List[Flux2KleinHuggingfaceImageGenerationModelActionConfig] = Field(default_factory=list, description="Actions this image generation component exposes to workflows.")

class HunyuanImageHuggingfaceImageGenerationModelComponentConfig(CommonHuggingfaceImageGenerationModelComponentConfig):
    architecture: Literal[HuggingfaceImageGenerationModelArchitecture.HUNYUAN_IMAGE]
    actions: List[HunyuanImageHuggingfaceImageGenerationModelActionConfig] = Field(default_factory=list, description="Actions this image generation component exposes to workflows.")

class QwenImageHuggingfaceImageGenerationModelComponentConfig(CommonHuggingfaceImageGenerationModelComponentConfig):
    architecture: Literal[HuggingfaceImageGenerationModelArchitecture.QWEN_IMAGE]
    text_encoder: Optional[ComponentRunConfig] = Field(default=None, description="External vision-text-encoding component whose output replaces the pipeline's built-in text encoder; when set, the bundled text_encoder and tokenizer are skipped at load time and prompt_embeds are injected per call.")
    actions: List[QwenImageHuggingfaceImageGenerationModelActionConfig] = Field(default_factory=list, description="Actions this image generation component exposes to workflows.")

class QwenImageEditHuggingfaceImageGenerationModelComponentConfig(CommonHuggingfaceImageGenerationModelComponentConfig):
    architecture: Literal[HuggingfaceImageGenerationModelArchitecture.QWEN_IMAGE_EDIT]
    text_encoder: Optional[ComponentRunConfig] = Field(default=None, description="External vision-text-encoding component whose output replaces the pipeline's built-in text encoder; when set, the bundled text_encoder, tokenizer and processor are skipped at load time and prompt_embeds are injected per call.")
    actions: List[QwenImageEditHuggingfaceImageGenerationModelActionConfig] = Field(default_factory=list, description="Actions this image editing component exposes to workflows.")

HuggingfaceImageGenerationModelComponentConfig = Annotated[
    Union[
        SdxlHuggingfaceImageGenerationModelComponentConfig,
        FluxHuggingfaceImageGenerationModelComponentConfig,
        Flux2HuggingfaceImageGenerationModelComponentConfig,
        Flux2KleinHuggingfaceImageGenerationModelComponentConfig,
        HunyuanImageHuggingfaceImageGenerationModelComponentConfig,
        QwenImageHuggingfaceImageGenerationModelComponentConfig,
        QwenImageEditHuggingfaceImageGenerationModelComponentConfig,
    ],
    Field(discriminator="architecture")
]
