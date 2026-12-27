from typing import Literal, Optional, List
from pydantic import Field
from mindor.dsl.schema.action import IdolImageTo3DModelActionConfig
from ..common import CommonImageTo3DModelComponentConfig
from .common import ImageTo3DModelFamily
from ....common import ModelDriverType, ModelProvider, ModelSubmoduleConfig

class IdolImageTo3DModelComponentConfig(CommonImageTo3DModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[ImageTo3DModelFamily.IDOL]
    image_encoder: Optional[ModelSubmoduleConfig] = Field(default=None, description="Overrides the image-conditioning encoder (currently DINOv3 ViT-H+/16); point at an ungated mirror of the gated upstream repo. Set `precision` here to control encoder dtype.")
    vae: Optional[ModelSubmoduleConfig] = Field(default=None, description="Overrides the latent VAE (currently FLUX.2 VAE); point at an ungated mirror of the gated upstream repo.")
    optimize: bool = Field(default=True, description="Enable CUDA-only sampling optimizations (torch.compile, batched CFG, TF32, cuDNN attention).")
    fast: bool = Field(default=False, description="Use the fused CUDA fast sampler; requires the `kernels` extra and an Ampere+ GPU.")
    actions: List[IdolImageTo3DModelActionConfig] = Field(default_factory=list, description="Actions this image-to-3d component exposes to workflows.")

    @classmethod
    def _default_model_provider(cls) -> ModelProvider:
        return ModelProvider.HUGGINGFACE

    @classmethod
    def _default_model_repository(cls) -> str:
        return "speridlabs/idol"
