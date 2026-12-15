from typing import Literal, List, Optional
from pydantic import Field
from mindor.dsl.schema.action import FFmpegRtmpPublisherActionConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from .common import CommonRtmpPublisherComponentConfig, RtmpPublisherDriverType

class FFmpegRtmpPublisherComponentConfig(CommonRtmpPublisherComponentConfig):
    driver: Literal[RtmpPublisherDriverType.FFMPEG]
    acceleration: Optional[MediaAccelerationConfig] = Field(default=None, description="Hardware acceleration settings applied to this component's ffmpeg invocations.")
    actions: List[FFmpegRtmpPublisherActionConfig] = Field(default_factory=list)
