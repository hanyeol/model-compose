from typing import Literal
from ...common import CommonModelComponentConfig, ModelTaskType

class CommonVideoUpscalingModelComponentConfig(CommonModelComponentConfig):
    task: Literal[ModelTaskType.VIDEO_UPSCALING]
