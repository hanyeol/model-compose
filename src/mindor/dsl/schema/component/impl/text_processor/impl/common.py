from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from enum import Enum
from pydantic import BaseModel, Field
from ...common import CommonComponentConfig, ComponentType

class TextProcessorDriverType(str, Enum):
    NATIVE = "native"

class CommonTextProcessorComponentConfig(CommonComponentConfig):
    type: Literal[ComponentType.TEXT_PROCESSOR]
    driver: TextProcessorDriverType = Field(..., description="Backend implementation used for text processing.")
