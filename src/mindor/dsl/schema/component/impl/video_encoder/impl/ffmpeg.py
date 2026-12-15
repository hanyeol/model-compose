from typing import Literal, List, Optional
from pydantic import Field
from mindor.dsl.schema.action import VideoEncoderActionConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from .common import CommonVideoEncoderComponentConfig, VideoEncoderDriverType

class FFmpegVideoEncoderComponentConfig(CommonVideoEncoderComponentConfig):
    driver: Literal[VideoEncoderDriverType.FFMPEG]
    acceleration: Optional[MediaAccelerationConfig] = Field(default=None, description="Hardware acceleration settings applied to this component's ffmpeg invocations.")
    actions: List[VideoEncoderActionConfig] = Field(default_factory=list)
