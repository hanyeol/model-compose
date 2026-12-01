from mindor.dsl.schema.component import ModelComponentConfig, HuggingfaceVideoToVideoModelArchitecture
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.VIDEO_TO_VIDEO, ModelDriverType.HUGGINGFACE)
class HuggingfaceVideoToVideoTaskDriver:
    """Architecture dispatcher for the HuggingFace video-to-video driver.

    The outer registry entry returns this class; `__new__` instantiates the
    per-architecture driver based on `component.architecture`.
    """

    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.architecture == HuggingfaceVideoToVideoModelArchitecture.ANIMATEDIFF:
            from .architectures.animatediff import AnimateDiffHuggingfaceVideoToVideoTaskDriver
            return AnimateDiffHuggingfaceVideoToVideoTaskDriver(owner, daemon)

        raise ValueError(f"Unknown architecture: {config.architecture}")
