from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from enum import Enum
from pydantic import BaseModel, Field
from ...common import CommonComponentConfig, ComponentType

class TextConverterDriverType(str, Enum):
    MARKDOWNIFY = "markdownify"

class CommonTextConverterComponentConfig(CommonComponentConfig):
    type: Literal[ComponentType.TEXT_CONVERTER]
    driver: TextConverterDriverType = Field(..., description="Backend library used for text conversion.")
