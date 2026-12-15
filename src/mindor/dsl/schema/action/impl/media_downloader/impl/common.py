from typing import Union, Optional, List
from pydantic import Field
from ...common import CommonActionConfig

class CommonMediaDownloaderActionConfig(CommonActionConfig):
    url: Union[str, List[str]] = Field(..., description="Source URL, or list of URLs, to download from.")
    return_metadata: Union[bool, str] = Field(default=False, description="Whether source metadata (title, duration, ...) is included alongside the downloaded media in the result.")
    metadata_only: Union[bool, str] = Field(default=False, description="Whether to fetch only the source metadata without downloading the media.")
    batch_size: Optional[Union[int, str]] = Field(default=None, description="Number of URLs downloaded concurrently per batch.")
