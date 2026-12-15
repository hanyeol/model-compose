from typing import Literal, List, Optional
from pydantic import Field
from mindor.dsl.schema.action import VideoSceneDetectorActionConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from .common import CommonVideoSceneDetectorComponentConfig, VideoSceneDetectorDriverType

class FFmpegVideoSceneDetectorComponentConfig(CommonVideoSceneDetectorComponentConfig):
    driver: Literal[VideoSceneDetectorDriverType.FFMPEG]
    acceleration: Optional[MediaAccelerationConfig] = Field(default=None, description="Hardware acceleration settings applied to this component's ffmpeg invocations.")
    actions: List[VideoSceneDetectorActionConfig] = Field(default_factory=list)
