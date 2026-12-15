from typing import Literal, List, Optional
from pydantic import Field
from mindor.dsl.schema.action import VideoClipperActionConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from .common import CommonVideoClipperComponentConfig, VideoClipperDriverType

class FFmpegVideoClipperComponentConfig(CommonVideoClipperComponentConfig):
    driver: Literal[VideoClipperDriverType.FFMPEG]
    acceleration: Optional[MediaAccelerationConfig] = Field(default=None, description="Hardware acceleration settings applied to this component's ffmpeg invocations.")
    actions: List[VideoClipperActionConfig] = Field(default_factory=list)
