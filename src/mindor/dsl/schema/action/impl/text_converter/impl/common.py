from typing import Type, Union, Literal, Optional, Dict, List, Tuple, Set, Annotated, Any
from pydantic import BaseModel, Field
from ...common import CommonActionConfig

class CommonTextConverterActionConfig(CommonActionConfig):
    text: Union[str, List[str]] = Field(..., description="Input HTML text or list of HTML texts to convert.")
    batch_size: Optional[Union[int, str]] = Field(default=None, description="Number of input texts processed per batch.")
