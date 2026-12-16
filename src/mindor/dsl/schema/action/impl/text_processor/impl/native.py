from typing import Union, Annotated
from pydantic import Field
from .common import (
    TextProcessorStripActionConfig,
    TextProcessorNormalizeActionConfig,
    TextProcessorTruncateActionConfig,
    TextProcessorReplaceActionConfig,
    TextProcessorConcatActionConfig,
)

NativeTextProcessorActionConfig = Annotated[
    Union[
        TextProcessorStripActionConfig,
        TextProcessorNormalizeActionConfig,
        TextProcessorTruncateActionConfig,
        TextProcessorReplaceActionConfig,
        TextProcessorConcatActionConfig,
    ],
    Field(discriminator="method")
]
