from pydantic import model_validator
from ..common import CommonFaceDetectionModelActionConfig

class BlazeFaceFaceDetectionModelActionConfig(CommonFaceDetectionModelActionConfig):
    @model_validator(mode="after")
    def reject_embedding(self):
        # BlazeFace emits bounding boxes and keypoints only; identity
        # embeddings come from a dedicated face-embedding model.
        if self.return_embedding is True:
            raise ValueError("'return_embedding' is not supported by the BlazeFace face detector; identity embeddings require a face-embedding model.")
        return self
