from typing import Union, Annotated
from pydantic import Field
from .minimax_h3 import MinimaxH3ImageGenerationModelComponentConfig
from .ming_image import MingImageImageGenerationModelComponentConfig

CustomImageGenerationModelComponentConfig = Annotated[
    Union[
        MinimaxH3ImageGenerationModelComponentConfig,
        MingImageImageGenerationModelComponentConfig,
    ],
    Field(discriminator="family")
]
