from mindor.dsl.schema.component import ModelComponentConfig, MinimaxH3ImageGenerationBackend
from mindor.core.component.base import ComponentService

class MinimaxH3ImageGenerationTaskDriver:
    """Backend dispatcher for the MiniMax-H3 image generation family.

    The outer family dispatch in `custom.py` returns this class, which in
    turn instantiates the per-backend driver based on `component.backend`.
    """

    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.backend == MinimaxH3ImageGenerationBackend.SOL:
            from .backends.sol import MinimaxH3SolImageGenerationTaskDriver
            return MinimaxH3SolImageGenerationTaskDriver(owner, daemon)

        from .backends.torch import MinimaxH3TorchImageGenerationTaskDriver
        return MinimaxH3TorchImageGenerationTaskDriver(owner, daemon)
