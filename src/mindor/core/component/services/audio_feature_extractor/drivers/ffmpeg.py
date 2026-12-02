from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Union, Tuple, List, Any
from mindor.dsl.schema.component import AudioFeatureExtractorComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import AudioFeatureExtractorActionConfig
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.utils.audio import AudioStream, decode_pcm_to_waveform
from mindor.core.utils.ffmpeg.audio import load_pcm_from_file, load_pcm_from_stream
from ....action.media import MediaInputPathResolver
from ..base import AudioFeatureExtractorDriver, AudioFeatureExtractorDriverType, register_audio_feature_extractor_driver
from ..base import ComponentActionContext
from .native import NativeAudioFeatureExtractorAction
import os

if TYPE_CHECKING:
    import numpy as np

class FFmpegAudioFeatureExtractorAction(NativeAudioFeatureExtractorAction):
    async def _load_pcm_samples(self, source: MediaSource, sample_rate: int) -> Tuple[np.ndarray, int]:
        input_path, spooled = await MediaInputPathResolver().resolve(source, streamable_media=[ "audio" ])

        try:
            if input_path is not None:
                pcm = await load_pcm_from_file(input_path, sample_rate, channels=1)
            else:
                pcm = await load_pcm_from_stream(
                    AudioStream(source.stream, source.format), sample_rate, channels=1,
                )

            return decode_pcm_to_waveform(pcm, "s16le", dtype="float32"), sample_rate
        finally:
            if spooled:
                try:
                    os.remove(input_path)
                except FileNotFoundError:
                    pass

@register_audio_feature_extractor_driver(AudioFeatureExtractorDriverType.FFMPEG)
class FFmpegAudioFeatureExtractorDriver(AudioFeatureExtractorDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "numpy" ]

    async def _run(
        self,
        action: AudioFeatureExtractorActionConfig,
        context: ComponentActionContext,
    ) -> Any:
        return await FFmpegAudioFeatureExtractorAction(
            self.owner,
            action
        ).run(context)
