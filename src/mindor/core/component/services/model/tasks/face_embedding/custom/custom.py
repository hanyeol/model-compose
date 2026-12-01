from mindor.dsl.schema.component import ModelComponentConfig, FaceEmbeddingModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.FACE_EMBEDDING, ModelDriverType.CUSTOM)
class CustomFaceEmbeddingTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == FaceEmbeddingModelFamily.INSIGHTFACE:
            from .insightface import InsightfaceFaceEmbeddingTaskDriver
            return InsightfaceFaceEmbeddingTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
