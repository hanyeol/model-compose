from typing import Union, Literal, Optional
from pydantic import Field, field_validator
from ..common import CommonVideoUpscalingModelActionConfig, CommonVideoUpscalingParamsConfig

ColorCorrection = Literal["lab", "wavelet", "wavelet_adaptive", "hsv", "adain", "none"]

class SeedVR2VideoUpscalingParamsConfig(CommonVideoUpscalingParamsConfig):
    resolution: Union[int, str] = Field(default=1080, description="Target shortest-edge resolution; aspect ratio preserved and overrides width/height when set.")
    batch_size: Union[int, str] = Field(default=5, description="Temporal window per diffusion pass; must satisfy 4n+1 (1, 5, 9, 13, ...).")
    uniform_batch_size: Union[bool, str] = Field(default=False, description="Whether to pad the final short batch to the full window size.")
    temporal_overlap: Union[int, str] = Field(default=0, description="Number of frames overlapped between consecutive batches and crossfaded with a Hann window.")
    prepend_frames: Union[int, str] = Field(default=0, description="Number of frames reflected at the clip start to warm up temporal context; stripped from the output.")
    color_correction: Union[ColorCorrection, str] = Field(default="lab", description="Post-decode color-matching method.")
    input_noise_scale: Union[float, str] = Field(default=0.0, description="Pixel-space augmentation strength, from 0.0 to 1.0.")
    latent_noise_scale: Union[float, str] = Field(default=0.0, description="Latent-space augmentation strength, from 0.0 to 1.0.")
    seed: Optional[Union[int, str]] = Field(default=None, description="Random seed used to make generation deterministic.")

    @field_validator("batch_size")
    def validate_batch_size(cls, value):
        # Upstream VAE requires temporal length = 4n+1. Template-string values are
        # resolved at runtime so we only validate the literal-int path here.
        if isinstance(value, int) and (value < 1 or (value - 1) % 4 != 0):
            raise ValueError(f"SeedVR2 batch_size must satisfy 4n+1 (1, 5, 9, 13, ...); got {value}")
        return value

class SeedVR2VideoUpscalingModelActionConfig(CommonVideoUpscalingModelActionConfig):
    params: SeedVR2VideoUpscalingParamsConfig = Field(default_factory=SeedVR2VideoUpscalingParamsConfig)
