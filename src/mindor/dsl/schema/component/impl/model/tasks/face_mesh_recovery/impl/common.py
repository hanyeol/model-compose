from typing import Literal
from ...common import CommonModelComponentConfig, ModelTaskType

class CommonFaceMeshRecoveryModelComponentConfig(CommonModelComponentConfig):
    task: Literal[ModelTaskType.FACE_MESH_RECOVERY]
