from enum import Enum

class MachineType(str, Enum):
    GENERIC = "generic"
    RUNPOD  = "runpod"
    VASTAI  = "vastai"
