from typing import Literal
from ...common import LanguageModelComponentConfig, ModelTaskType

class CommonVisionTextEncodingModelComponentConfig(LanguageModelComponentConfig):
    task: Literal[ModelTaskType.VISION_TEXT_ENCODING]
