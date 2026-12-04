from typing import Union
from .minimax_h3 import MinimaxH3ImageGenerationModelActionConfig
from .ming_image import MingImageImageGenerationModelActionConfig

CustomImageGenerationModelActionConfig = Union[
    MinimaxH3ImageGenerationModelActionConfig,
    MingImageImageGenerationModelActionConfig,
]
