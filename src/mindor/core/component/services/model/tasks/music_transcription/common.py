from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import CommonMusicTranscriptionModelActionConfig
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.variable.atomic import AtomicList
from mindor.core.utils.iterators import BatchSourceIterator
from ...base import ComponentActionContext, ModelTaskComponentAction, ModelTaskDriver

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    import torch

class MusicTranscriptNotes(AtomicList):
    def __log__(self) -> str:
        return f"<MusicTranscriptNotes count={len(self)}>"

class MusicTranscriptionTaskAction(ModelTaskComponentAction):
    config: CommonMusicTranscriptionModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: CommonMusicTranscriptionModelActionConfig,
        driver: ModelTaskDriver,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver)

        self.device: Optional[torch.device] = device

    async def run(self, context: ComponentActionContext) -> Any:
        audio      = await context.render_audio(self.config.audio)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(context)

        is_single_input  = not isinstance(audio, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(audio, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_audios in BatchSourceIterator(audio, batch_size=batch_size or 1):
                    batch_results = await self._transcribe_batch(batch_audios, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(audio, StreamChunkIterator) and audio.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[Any] = []
            async for batch_audios in BatchSourceIterator(audio, batch_size=batch_size or 1):
                batch_results = await self._transcribe_batch(batch_audios, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        onset_threshold = await context.render_scalar(self.config.params.onset_threshold, float)
        frame_threshold = await context.render_scalar(self.config.params.frame_threshold, float)
        return_midi     = await context.render_scalar(self.config.return_midi, bool)
        return_notes    = await context.render_scalar(self.config.return_notes, bool)
        return_metadata = await context.render_scalar(self.config.return_metadata, bool)

        if return_midi is False and return_notes is False:
            raise ValueError("Either 'return_midi' or 'return_notes' must be true.")

        return {
            "onset_threshold": onset_threshold,
            "frame_threshold": frame_threshold,
            "return_midi":     return_midi,
            "return_notes":    return_notes,
            "return_metadata": return_metadata,
        }

    @abstractmethod
    async def _transcribe_batch(
        self,
        audios: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        pass
