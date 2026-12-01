from mindor.dsl.schema.component import ModelComponentConfig, MinimaxH3Backend
from mindor.core.component.base import ComponentService

class MinimaxH3TextToVideoTaskDriver:
    """Backend dispatcher for the MiniMax-H3 text-to-video family.

    The outer family dispatch in `custom.py` returns this class, which in
    turn instantiates the per-backend driver based on `component.backend`.
    """

    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.backend == MinimaxH3Backend.SOL:
            from .backends.sol import MinimaxH3SolTextToVideoTaskDriver
            return MinimaxH3SolTextToVideoTaskDriver(owner, daemon)

        from .backends.torch import MinimaxH3TorchTextToVideoTaskDriver
        return MinimaxH3TorchTextToVideoTaskDriver(owner, daemon)
