from typing import Literal, List, Optional
from pydantic import Field
from mindor.dsl.schema.action import FFmpegVideoProcessorActionConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from .common import CommonVideoProcessorComponentConfig, VideoProcessorDriverType

class FFmpegVideoProcessorComponentConfig(CommonVideoProcessorComponentConfig):
    driver: Literal[VideoProcessorDriverType.FFMPEG]
    acceleration: Optional[MediaAccelerationConfig] = Field(default=None, description="Hardware acceleration settings applied to this component's ffmpeg invocations.")
    actions: List[FFmpegVideoProcessorActionConfig] = Field(default_factory=list)
