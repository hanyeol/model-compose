from typing import Literal, List, Optional
from pydantic import Field
from mindor.dsl.schema.action import FFmpegVideoAnalyzerActionConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from .common import CommonVideoAnalyzerComponentConfig, VideoAnalyzerDriverType

class FFmpegVideoAnalyzerComponentConfig(CommonVideoAnalyzerComponentConfig):
    driver: Literal[VideoAnalyzerDriverType.FFMPEG]
    acceleration: Optional[MediaAccelerationConfig] = Field(default=None, description="Hardware acceleration settings applied to this component's ffmpeg invocations.")
    actions: List[FFmpegVideoAnalyzerActionConfig] = Field(default_factory=list)
