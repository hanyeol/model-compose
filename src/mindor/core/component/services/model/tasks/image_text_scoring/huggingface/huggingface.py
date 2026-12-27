from mindor.dsl.schema.component import HuggingfaceImageTextScoringModelArchitecture
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_TEXT_SCORING, ModelDriverType.HUGGINGFACE)
class HuggingfaceImageTextScoringTaskDriver:
    """Architecture dispatcher for the HuggingFace image-text-scoring driver.

    The outer registry entry returns this class; `__new__` instantiates the
    per-architecture driver based on `component.architecture`. CLIP and
    SigLIP share the dual-encoder cosine-similarity forward and point at the
    same `clip` driver; Qwen3-VL uses the VQAScore yes/no approach with its
    own driver.
    """

    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.architecture == HuggingfaceImageTextScoringModelArchitecture.CLIP:
            from .architectures.clip import ClipHuggingfaceImageTextScoringTaskDriver
            return ClipHuggingfaceImageTextScoringTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceImageTextScoringModelArchitecture.SIGLIP:
            from .architectures.clip import ClipHuggingfaceImageTextScoringTaskDriver
            return ClipHuggingfaceImageTextScoringTaskDriver(owner, daemon)

        if config.architecture == HuggingfaceImageTextScoringModelArchitecture.QWEN3_VL:
            from .architectures.qwen3_vl import Qwen3VlHuggingfaceImageTextScoringTaskDriver
            return Qwen3VlHuggingfaceImageTextScoringTaskDriver(owner, daemon)

        raise ValueError(f"Unknown architecture: {config.architecture}")
