from mindor.dsl.schema.component import ModelComponentConfig, ImageGenerationModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.IMAGE_GENERATION, ModelDriverType.CUSTOM)
class CustomImageGenerationTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == ImageGenerationModelFamily.MINIMAX_H3:
            from .minimax_h3.minimax_h3 import MinimaxH3ImageGenerationTaskDriver
            return MinimaxH3ImageGenerationTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
