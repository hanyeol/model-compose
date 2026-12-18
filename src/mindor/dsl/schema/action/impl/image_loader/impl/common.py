from typing import Union, Optional, List
from pydantic import Field
from ...common import CommonActionConfig

class CommonImageLoaderActionConfig(CommonActionConfig):
    source: Union[str, List[str]] = Field(..., description="Image source as path, URL, upload stream, data URI, or raw bytes.")
    format: Optional[str] = Field(default=None, description="Input format hint; inferred from file extension when omitted.")
    batch_size: Optional[Union[int, str]] = Field(default=None, description="Number of sources processed per batch.")
