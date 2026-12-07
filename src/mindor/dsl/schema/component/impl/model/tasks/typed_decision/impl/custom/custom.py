from typing import Union, Annotated
from pydantic import Field
from .kev import KevTypedDecisionModelComponentConfig
from .nimble import NimbleTypedDecisionModelComponentConfig
from .laya import LayaTypedDecisionModelComponentConfig
from .clef import ClefTypedDecisionModelComponentConfig
from .d3 import D3TypedDecisionModelComponentConfig

CustomTypedDecisionModelComponentConfig = Annotated[
    Union[
        KevTypedDecisionModelComponentConfig,
        NimbleTypedDecisionModelComponentConfig,
        LayaTypedDecisionModelComponentConfig,
        ClefTypedDecisionModelComponentConfig,
        D3TypedDecisionModelComponentConfig,
    ],
    Field(discriminator="family")
]
