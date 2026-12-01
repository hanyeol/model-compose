from mindor.dsl.schema.component import ModelComponentConfig, FaceEmotionClassificationModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.FACE_EMOTION_CLASSIFICATION, ModelDriverType.CUSTOM)
class CustomFaceEmotionClassificationTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == FaceEmotionClassificationModelFamily.HSEMOTION:
            from .hsemotion import HSEmotionFaceEmotionClassificationTaskDriver
            return HSEmotionFaceEmotionClassificationTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
