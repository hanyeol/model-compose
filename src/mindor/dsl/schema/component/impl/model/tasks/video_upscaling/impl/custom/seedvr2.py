from typing import Union, Literal, Optional, List
from pydantic import Field
from mindor.dsl.schema.action import SeedVR2VideoUpscalingModelActionConfig
from ..common import CommonVideoUpscalingModelComponentConfig
from .common import VideoUpscalingModelFamily
from ....common import ModelDriverType

SeedVR2Variant = Literal["3b", "7b", "7b_sharp"]
SeedVR2AttentionBackend = Literal["sdpa", "flash_attn_2", "flash_attn_3", "sageattn_2", "sageattn_3"]

class SeedVR2VideoUpscalingModelComponentConfig(CommonVideoUpscalingModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[VideoUpscalingModelFamily.SEEDVR2]
    variant: Union[SeedVR2Variant, str] = Field(default="3b", description="Model size / family selector; 3B fits 24 GB-class cards, 7B targets A100/H100.")
    vae: str = Field(default="ema_vae_fp16.safetensors", description="VAE checkpoint filename inside the model's HuggingFace repository.")
    attention_backend: Union[SeedVR2AttentionBackend, str] = Field(default="sdpa", description="Attention kernel; sdpa is the safe default and avoids the flash-attn build step.")
    block_swap: Union[int, str] = Field(default=0, description="Number of DiT transformer blocks offloaded via BlockSwap; 0 disables.")
    block_swap_device: Optional[str] = Field(default=None, description="Target device for BlockSwap (e.g. 'cpu', 'cuda:1'); required when block_swap > 0.")
    vae_tile_size: Optional[Union[int, str]] = Field(default=None, description="Edge size in pixels for VAE tiled encode/decode; null disables tiling.")
    vae_tile_overlap: Union[int, str] = Field(default=128, description="Overlap in pixels between adjacent VAE tiles.")
    actions: List[SeedVR2VideoUpscalingModelActionConfig] = Field(default_factory=list, description="Actions this video upscaling component exposes to workflows.")
