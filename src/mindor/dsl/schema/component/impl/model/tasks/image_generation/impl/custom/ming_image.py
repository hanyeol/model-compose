from typing import Literal, List, Optional, Dict, Any
from pydantic import Field, model_validator
from mindor.dsl.schema.action import MingImageImageGenerationModelActionConfig
from mindor.dsl.utils.path import is_local_path
from ..common import CommonImageGenerationModelComponentConfig
from .common import ImageGenerationModelFamily
from ....common import ModelDriverType, ModelProvider

_DEFAULT_MODEL_REPOSITORY = "inclusionAI/Ming-Image-0.2-Design"

class MingImageImageGenerationModelComponentConfig(CommonImageGenerationModelComponentConfig):
    driver: Literal[ModelDriverType.CUSTOM] = Field(default=ModelDriverType.CUSTOM)
    family: Literal[ImageGenerationModelFamily.MING_IMAGE]
    attn_implementation: Literal[ "eager", "sdpa", "flash_attention_2" ] = Field(default="eager", description="Attention kernel used by the Ming-Image transformer; `flash_attention_2` needs the `flash-attn` package.")
    cpu_offload: bool = Field(default=False, description="Spread submodules across GPU and CPU to fit single-GPU hosts; adds latency for every forward pass that crosses the device boundary.")
    actions: List[MingImageImageGenerationModelActionConfig] = Field(default_factory=list, description="Actions this image generation component exposes to workflows.")

    @model_validator(mode="before")
    def inflate_model(cls, values: Dict[str, Any]):
        model = values.get("model")
        if model is None:
            model = _DEFAULT_MODEL_REPOSITORY
        if isinstance(model, str):
            if is_local_path(model):
                values["model"] = { "provider": ModelProvider.LOCAL, "path": model }
            else:
                values["model"] = { "provider": ModelProvider.HUGGINGFACE, "repository": model }
        return values
