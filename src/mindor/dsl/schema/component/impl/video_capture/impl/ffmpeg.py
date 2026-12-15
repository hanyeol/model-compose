from typing import Literal, List, Optional
from pydantic import Field
from mindor.dsl.schema.action import VideoCaptureActionConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from .common import CommonVideoCaptureComponentConfig, VideoCaptureDriverType

class FFmpegVideoCaptureComponentConfig(CommonVideoCaptureComponentConfig):
    driver: Literal[VideoCaptureDriverType.FFMPEG]
    acceleration: Optional[MediaAccelerationConfig] = Field(default=None, description="Hardware acceleration settings applied to this component's ffmpeg invocations.")
    actions: List[VideoCaptureActionConfig] = Field(default_factory=list)
