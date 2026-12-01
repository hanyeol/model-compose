from mindor.dsl.schema.component import ModelComponentConfig, FaceSwapModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.FACE_SWAP, ModelDriverType.CUSTOM)
class CustomFaceSwapTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == FaceSwapModelFamily.INSIGHTFACE:
            from .insightface import InsightfaceFaceSwapTaskDriver

            return InsightfaceFaceSwapTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
