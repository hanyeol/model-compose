from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from pydantic import BaseModel, Field
from mindor.dsl.schema.action import MarkdownifyTextConverterActionConfig
from .common import CommonTextConverterComponentConfig, TextConverterDriverType

class MarkdownifyTextConverterComponentConfig(CommonTextConverterComponentConfig):
    driver: Literal[TextConverterDriverType.MARKDOWNIFY]
    actions: List[MarkdownifyTextConverterActionConfig] = Field(default_factory=list)
