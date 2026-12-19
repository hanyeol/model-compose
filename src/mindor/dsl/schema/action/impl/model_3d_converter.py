from typing import Union, Optional, List
from pydantic import Field
from mindor.dsl.schema.common.model_3d import Model3DFormat
from .common import CommonActionConfig

class Model3DConverterActionConfig(CommonActionConfig):
    model_3d: Union[str, List[str]] = Field(..., description="3D model source or list of sources to convert.")
    format: Optional[Union[Model3DFormat, str]] = Field(default=None, description="Output 3D file format.")
    min_opacity: Optional[Union[float, str]] = Field(default=None, description="Minimum opacity for keeping points when converting a colored point cloud.")
    batch_size: Optional[Union[int, str]] = Field(default=None, description="Number of input models processed per batch.")
