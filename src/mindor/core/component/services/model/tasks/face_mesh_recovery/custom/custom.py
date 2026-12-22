from mindor.dsl.schema.component import FaceMeshRecoveryModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.FACE_MESH_RECOVERY, ModelDriverType.CUSTOM)
class CustomFaceMeshRecoveryTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == FaceMeshRecoveryModelFamily.GNM:
            from .gnm import GNMFaceMeshRecoveryTaskDriver
            return GNMFaceMeshRecoveryTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
