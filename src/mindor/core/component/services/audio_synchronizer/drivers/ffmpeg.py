from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Tuple, List, Any, Union
from mindor.dsl.schema.component import AudioSynchronizerComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import AudioSynchronizerActionConfig
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.utils.audio import AudioStream, decode_pcm_to_waveform
from mindor.core.utils.ffmpeg.audio import load_pcm_from_file, load_pcm_from_stream
from ....action.media import MediaInputPathResolver
from ..base import AudioSynchronizerDriver, AudioSynchronizerDriverType, register_audio_synchronizer_driver
from ..base import ComponentActionContext
from .native import NativeAudioSynchronizerAction
import os

if TYPE_CHECKING:
    import numpy as np

class FFmpegAudioSynchronizerAction(NativeAudioSynchronizerAction):
    async def _load_pcm_samples(self, source: MediaSource, sample_rate: int) -> Tuple[np.ndarray, int]:
        input_path, spooled = await MediaInputPathResolver().resolve(source, streamable_media=[ "audio" ])

        try:
            if input_path is not None:
                pcm = await load_pcm_from_file(input_path, sample_rate, channels=1)
            else:
                pcm = await load_pcm_from_stream(AudioStream(source.stream, source.format), sample_rate, channels=1)

            return decode_pcm_to_waveform(pcm, "s16le", dtype="float32"), sample_rate
        finally:
            if spooled:
                try:
                    os.remove(input_path)
                except FileNotFoundError:
                    pass

@register_audio_synchronizer_driver(AudioSynchronizerDriverType.FFMPEG)
class FFmpegAudioSynchronizerDriver(AudioSynchronizerDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "numpy" ]

    async def _run(
        self,
        action: AudioSynchronizerActionConfig,
        context: ComponentActionContext,
    ) -> Any:
        return await FFmpegAudioSynchronizerAction(
            self.owner,
            action
        ).run(context)
