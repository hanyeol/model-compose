from mindor.dsl.schema.component import ModelComponentConfig, PestoBackend
from mindor.core.component.base import ComponentService

class PestoMusicPitchEstimationTaskDriver:
    """Backend dispatcher for the PESTO music pitch estimation family.

    The outer family dispatch in `custom.py` returns this class, which in
    turn instantiates the per-backend driver based on `component.backend`.
    """

    def __new__(cls, owner: ComponentService, daemon: bool):
        config = owner.config

        if config.backend == PestoBackend.TORCH:
            from .backends.torch import PestoTorchMusicPitchEstimationTaskDriver
            return PestoTorchMusicPitchEstimationTaskDriver(owner, daemon)

        if config.backend == PestoBackend.ONNX:
            from .backends.onnx import PestoOnnxMusicPitchEstimationTaskDriver
            return PestoOnnxMusicPitchEstimationTaskDriver(owner, daemon)

        raise ValueError(f"Unknown backend: {config.backend}")
