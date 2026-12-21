from typing import Literal
from ...common import CommonModelComponentConfig, ModelTaskType

class CommonModel3DRiggingModelComponentConfig(CommonModelComponentConfig):
    task: Literal[ModelTaskType.MODEL_3D_RIGGING]
