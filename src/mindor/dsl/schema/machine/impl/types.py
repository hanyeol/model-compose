from enum import Enum

class MachineType(str, Enum):
    SSH    = "ssh"
    RUNPOD = "runpod"
    VASTAI = "vastai"
