from mindor.dsl.schema.component import ModelComponentConfig, HumanMeshRecoveryModelFamily
from mindor.core.component.base import ComponentService
from ....base import ModelTaskType, ModelDriverType, register_model_task_driver

@register_model_task_driver(ModelTaskType.HUMAN_MESH_RECOVERY, ModelDriverType.CUSTOM)
class CustomHumanMeshRecoveryTaskDriver:
    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.family == HumanMeshRecoveryModelFamily.HMR2:
            from .hmr2 import HMR2HumanMeshRecoveryTaskDriver
            return HMR2HumanMeshRecoveryTaskDriver(owner, daemon)

        if config.family == HumanMeshRecoveryModelFamily.GVHMR:
            from .gvhmr import GVHMRHumanMeshRecoveryTaskDriver
            return GVHMRHumanMeshRecoveryTaskDriver(owner, daemon)

        if config.family == HumanMeshRecoveryModelFamily.GEM_X:
            from .gem_x import GemXHumanMeshRecoveryTaskDriver
            return GemXHumanMeshRecoveryTaskDriver(owner, daemon)

        raise ValueError(f"Unknown family: {config.family}")
