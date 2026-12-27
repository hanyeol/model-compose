from typing import Union, Annotated
from pydantic import Field
from .common import (
    CommonDataQueueEnqueueActionConfig,
    CommonDataQueueDequeueActionConfig,
    CommonDataQueueDiscardActionConfig,
)

class MemoryDataQueueEnqueueActionConfig(CommonDataQueueEnqueueActionConfig):
    pass

class MemoryDataQueueDequeueActionConfig(CommonDataQueueDequeueActionConfig):
    pass

class MemoryDataQueueDiscardActionConfig(CommonDataQueueDiscardActionConfig):
    pass

MemoryDataQueueActionConfig = Annotated[
    Union[
        MemoryDataQueueEnqueueActionConfig,
        MemoryDataQueueDequeueActionConfig,
        MemoryDataQueueDiscardActionConfig,
    ],
    Field(discriminator="method")
]
