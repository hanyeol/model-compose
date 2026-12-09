from abc import ABC
from mindor.dsl.schema.machine import CommonMachineConfig

class CommonMachine(ABC):
    """Marker base for machine (location) lifecycle wrappers.

    A ``*Machine`` owns one remote compute target (RunPod pod, Vast.ai
    instance, SSH host) and exposes a lifecycle for its parent manager to
    drive — knows nothing about IPC protocols, codecs, or channels. Siblings
    of the isolation-side ``CommonRuntime`` family; the two axes compose at
    dispatch time (one isolation runtime running inside one machine)."""
    def __init__(self, config: CommonMachineConfig, verbose: bool = False):
        self.config: CommonMachineConfig = config
        self.verbose: bool = verbose
