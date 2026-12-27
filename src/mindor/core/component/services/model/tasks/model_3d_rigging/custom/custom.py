from mindor.dsl.schema.component import ModelComponentConfig, Model3DRiggingModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.MODEL_3D_RIGGING, ModelDriverType.CUSTOM)
class CustomModel3DRiggingTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == Model3DRiggingModelFamily.UNIRIG:
            from .unirig import UniRigModel3DRiggingTaskDriver
            return UniRigModel3DRiggingTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
