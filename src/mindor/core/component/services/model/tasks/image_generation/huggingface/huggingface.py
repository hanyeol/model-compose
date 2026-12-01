from mindor.dsl.schema.component import ModelComponentConfig, HuggingfaceImageGenerationModelArchitecture
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_GENERATION, ModelDriverType.HUGGINGFACE)
class HuggingfaceImageGenerationTaskDriver:
    """Architecture dispatcher for the HuggingFace image-generation driver.

    The outer registry entry returns this class; `__new__` instantiates the
    per-architecture driver based on `component.architecture`.
    """

    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.architecture == HuggingfaceImageGenerationModelArchitecture.SDXL:
            from .architectures.sdxl import SdxlHuggingfaceImageGenerationTaskDriver
            return SdxlHuggingfaceImageGenerationTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceImageGenerationModelArchitecture.FLUX:
            from .architectures.flux import FluxHuggingfaceImageGenerationTaskDriver
            return FluxHuggingfaceImageGenerationTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceImageGenerationModelArchitecture.FLUX_2:
            from .architectures.flux2 import Flux2HuggingfaceImageGenerationTaskDriver
            return Flux2HuggingfaceImageGenerationTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceImageGenerationModelArchitecture.FLUX_2_KLEIN:
            from .architectures.flux2_klein import Flux2KleinHuggingfaceImageGenerationTaskDriver
            return Flux2KleinHuggingfaceImageGenerationTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceImageGenerationModelArchitecture.HUNYUAN_IMAGE:
            from .architectures.hunyuan_image import HunyuanImageHuggingfaceImageGenerationTaskDriver
            return HunyuanImageHuggingfaceImageGenerationTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceImageGenerationModelArchitecture.QWEN_IMAGE:
            from .architectures.qwen_image import QwenImageHuggingfaceImageGenerationTaskDriver
            return QwenImageHuggingfaceImageGenerationTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceImageGenerationModelArchitecture.QWEN_IMAGE_EDIT:
            from .architectures.qwen_image_edit import QwenImageEditHuggingfaceImageGenerationTaskDriver
            return QwenImageEditHuggingfaceImageGenerationTaskDriver(owner, daemon)

        raise ValueError(f"Unknown architecture: {config.architecture}")
