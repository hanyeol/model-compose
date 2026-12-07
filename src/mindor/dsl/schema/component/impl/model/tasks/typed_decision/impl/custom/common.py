from enum import Enum

class TypedDecisionModelFamily(str, Enum):
    KEV    = "kev"
    NIMBLE = "nimble"
    LAYA   = "laya"
    CLEF   = "clef"
    D3     = "d3"
