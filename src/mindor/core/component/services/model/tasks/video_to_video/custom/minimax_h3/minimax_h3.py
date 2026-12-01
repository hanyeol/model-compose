from mindor.dsl.schema.component import ModelComponentConfig, MinimaxH3VideoToVideoBackend
from mindor.core.component.base import ComponentService

class MinimaxH3VideoToVideoTaskDriver:
    """Backend dispatcher for the MiniMax-H3 video-to-video (ref2va) family.

    The outer family dispatch in `custom.py` returns this class, which in
    turn instantiates the per-backend driver based on `component.backend`.
    """

    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.backend == MinimaxH3VideoToVideoBackend.SOL:
            from .backends.sol import MinimaxH3SolVideoToVideoTaskDriver
            return MinimaxH3SolVideoToVideoTaskDriver(owner, daemon)

        from .backends.torch import MinimaxH3TorchVideoToVideoTaskDriver
        return MinimaxH3TorchVideoToVideoTaskDriver(owner, daemon)
