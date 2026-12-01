from mindor.dsl.schema.component import ModelComponentConfig, HuggingfaceVisionTextEncodingModelArchitecture
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.VISION_TEXT_ENCODING, ModelDriverType.HUGGINGFACE)
class HuggingfaceVisionTextEncodingTaskDriver:
    """Architecture dispatcher for the HuggingFace vision-text-encoding driver.

    The outer registry entry returns this class; `__new__` instantiates the
    per-architecture driver based on `component.architecture`.
    """

    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.architecture == HuggingfaceVisionTextEncodingModelArchitecture.QWEN_IMAGE:
            from .architectures.qwen_image import QwenImageHuggingfaceVisionTextEncodingTaskDriver
            return QwenImageHuggingfaceVisionTextEncodingTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceVisionTextEncodingModelArchitecture.QWEN_IMAGE_EDIT:
            from .architectures.qwen_image_edit import QwenImageEditHuggingfaceVisionTextEncodingTaskDriver
            return QwenImageEditHuggingfaceVisionTextEncodingTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceVisionTextEncodingModelArchitecture.MINIMAX_H3:
            from .architectures.minimax_h3 import MinimaxH3HuggingfaceVisionTextEncodingTaskDriver
            return MinimaxH3HuggingfaceVisionTextEncodingTaskDriver(owner, daemon)

        raise ValueError(f"Unknown architecture: {config.architecture}")
