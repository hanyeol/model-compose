from typing import Union, List
from pydantic import Field
from ..common import CommonFaceMeshRecoveryModelActionConfig

class GNMFaceMeshRecoveryModelActionConfig(CommonFaceMeshRecoveryModelActionConfig):
    image: Union[str, List[str]] = Field(..., description="Input image or list of images to recover face meshes from.")
