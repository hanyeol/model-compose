from typing import Literal, List, Optional
from pydantic import Field
from mindor.dsl.schema.action import VideoConverterActionConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from .common import CommonVideoConverterComponentConfig, VideoConverterDriverType

class FFmpegVideoConverterComponentConfig(CommonVideoConverterComponentConfig):
    driver: Literal[VideoConverterDriverType.FFMPEG]
    acceleration: Optional[MediaAccelerationConfig] = Field(default=None, description="Hardware acceleration settings applied to this component's ffmpeg invocations.")
    actions: List[VideoConverterActionConfig] = Field(default_factory=list)
