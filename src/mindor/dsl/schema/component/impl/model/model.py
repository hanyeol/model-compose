from typing import Union, Dict, Annotated, Any
from pydantic import Field
from ..common import ComponentType, component_validator
from .tasks import *

ModelComponentConfig = Annotated[
    Union[
        TextGenerationModelComponentConfig,
        ChatCompletionModelComponentConfig,
        TextToTextModelComponentConfig,
        TextClassificationModelComponentConfig,
        TextEmbeddingModelComponentConfig,
        VisionTextEncodingModelComponentConfig,
        TextRerankingModelComponentConfig,
        TypedDecisionModelComponentConfig,
        ImageToTextModelComponentConfig,
        ImageTextToTextModelComponentConfig,
        ImageGenerationModelComponentConfig,
        ImageEmbeddingModelComponentConfig,
        VideoEmbeddingModelComponentConfig,
        ImageTextScoringModelComponentConfig,
        VideoTextScoringModelComponentConfig,
        ImageUpscalingModelComponentConfig,
        ImageDeblurringModelComponentConfig,
        ImageBackgroundRemovalModelComponentConfig,
        ImageSegmentationModelComponentConfig,
        DepthEstimationModelComponentConfig,
        ImageEdgeDetectionModelComponentConfig,
        TextToVideoModelComponentConfig,
        ImageToVideoModelComponentConfig,
        VideoToVideoModelComponentConfig,
        VideoUpscalingModelComponentConfig,
        ImageTo3DModelComponentConfig,
        Model3DRiggingModelComponentConfig,
        TalkingHeadModelComponentConfig,
        LipSyncModelComponentConfig,
        ObjectDetectionModelComponentConfig,
        ObjectTrackingModelComponentConfig,
        ShotBoundaryDetectionModelComponentConfig,
        FaceDetectionModelComponentConfig,
        PoseDetectionModelComponentConfig,
        PoseTrackingModelComponentConfig,
        HandDetectionModelComponentConfig,
        HumanMeshRecoveryModelComponentConfig,
        FaceMeshRecoveryModelComponentConfig,
        FaceEmbeddingModelComponentConfig,
        FaceTrackingModelComponentConfig,
        FaceSwapModelComponentConfig,
        FaceEmotionClassificationModelComponentConfig,
        ActiveSpeakerDetectionModelComponentConfig,
        TextToSpeechModelComponentConfig,
        SpeechToTextModelComponentConfig,
        AudioSourceSeparationModelComponentConfig,
        AudioTextAlignmentModelComponentConfig,
        VoiceActivityDetectionModelComponentConfig,
        SpeakerDiarizationModelComponentConfig,
        MusicGenerationModelComponentConfig,
        MusicPerformanceModelComponentConfig,
        MotionGenerationModelComponentConfig,
        MusicSourceSeparationModelComponentConfig,
        MusicTranscriptionModelComponentConfig,
        MusicBeatTrackingModelComponentConfig,
        MusicPitchEstimationModelComponentConfig,
        MusicEmbeddingModelComponentConfig,
        VoiceEmbeddingModelComponentConfig
    ],
    Field(discriminator="task")
]

@component_validator(ComponentType.MODEL, mode="before")
def inflate_default_driver(values: Dict[str, Any]) -> None:
    if "driver" not in values:
        values["driver"] = ModelDriverType.HUGGINGFACE
