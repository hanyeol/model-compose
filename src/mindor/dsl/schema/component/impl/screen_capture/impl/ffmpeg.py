from typing import Literal, List, Optional
from pydantic import Field
from mindor.dsl.schema.action import ScreenCaptureActionConfig
from mindor.dsl.schema.common.media import MediaAccelerationConfig
from .common import CommonScreenCaptureComponentConfig, ScreenCaptureDriverType

class FFmpegScreenCaptureComponentConfig(CommonScreenCaptureComponentConfig):
    driver: Literal[ScreenCaptureDriverType.FFMPEG]
    acceleration: Optional[MediaAccelerationConfig] = Field(default=None, description="Hardware acceleration settings applied to this component's ffmpeg invocations.")
    actions: List[ScreenCaptureActionConfig] = Field(default_factory=list)
