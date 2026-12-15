from typing import Literal, List, Optional
from pydantic import Field
from mindor.dsl.schema.action import FFmpegVideoFrameExtractorActionConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from .common import CommonVideoFrameExtractorComponentConfig, VideoFrameExtractorDriverType

class FFmpegVideoFrameExtractorComponentConfig(CommonVideoFrameExtractorComponentConfig):
    driver: Literal[VideoFrameExtractorDriverType.FFMPEG]
    acceleration: Optional[MediaAccelerationConfig] = Field(default=None, description="Hardware acceleration settings applied to this component's ffmpeg invocations.")
    actions: List[FFmpegVideoFrameExtractorActionConfig] = Field(default_factory=list)
