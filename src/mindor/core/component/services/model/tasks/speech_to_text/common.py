from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import SpeechToTextModelActionConfig
from mindor.core.foundation.streaming.iterators import StreamChunkIterator, StreamIterator
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from ...base import ComponentActionContext, ModelTaskComponentAction, ModelTaskDriver

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    import torch

class SpeechToTextTaskAction(ModelTaskComponentAction):
    config: SpeechToTextModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: SpeechToTextModelActionConfig,
        driver: ModelTaskDriver,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver)

        self.device: Optional[torch.device] = device

    async def run(self, context: ComponentActionContext) -> Any:
        audio       = await context.render_audio(self.config.audio)
        batch_size  = await context.render_variable(self.config.batch_size)
        streaming   = await context.render_variable(self.config.streaming)
        time_offset = await context.render_time(self.config.time_offset, 0.0)

        params = await self._resolve_params(context)

        is_single_input  = not isinstance(audio, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(audio, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_audios, batch_offsets in BatchSourceIterator((audio, time_offset), batch_size=batch_size or 1):
                    batch_results = await self._transcribe_batch(batch_audios, params, streaming, context.cancellation_token)
                    for result, offset in zip(batch_results, batch_offsets):
                        if streaming:
                            async def _stream_chunk_generator(result=result, offset=offset, scope=f"stream:{id(result)}"):
                                async for chunk in result:
                                    if chunk:
                                        chunk = self._apply_time_offset(chunk, offset)
                                        context.register_source("result[]", chunk, scope=scope)
                                        yield (await context.render_variable(self.config.output, scope=scope)) if not is_direct_output else chunk

                            yield StreamChunkIterator(_stream_chunk_generator(), is_fragmented=True)
                        else:
                            result = self._apply_time_offset(result, offset)
                            context.register_source("result", result)
                            yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(audio, StreamChunkIterator) and audio.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[Any] = []
            async for batch_audios, batch_offsets in BatchSourceIterator((audio, time_offset), batch_size=batch_size or 1):
                batch_results = await self._transcribe_batch(batch_audios, params, streaming, context.cancellation_token)
                for result, offset in zip(batch_results, batch_offsets):
                    if streaming:
                        async def _stream_chunk_generator(result=result, offset=offset, scope=f"stream:{id(result)}"):
                            async for chunk in result:
                                if chunk:
                                    chunk = self._apply_time_offset(chunk, offset)
                                    context.register_source("result[]", chunk, scope=scope)
                                    yield (await context.render_variable(self.config.output, scope=scope)) if not is_direct_output else chunk

                        results.append(StreamChunkIterator(_stream_chunk_generator(), is_fragmented=True))
                    else:
                        results.append(self._apply_time_offset(result, offset))

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not streaming and not is_direct_output else result

    @staticmethod
    def _apply_time_offset(value: Any, offset: float) -> Any:
        if isinstance(value, dict):
            value = dict(value)

            if "start_time" in value:
                value["start_time"] = value["start_time"] + offset

            if "end_time" in value:
                value["end_time"] = value["end_time"] + offset

            if isinstance(value.get("words"), list):
                value["words"] = [ SpeechToTextTaskAction._apply_time_offset(word, offset) for word in value["words"] ]

            return value

        if isinstance(value, list):
            return [ SpeechToTextTaskAction._apply_time_offset(item, offset) for item in value ]

        return value

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        language          = await context.render_scalar(self.config.language, str)
        return_timestamps = await context.render_scalar(self.config.return_timestamps, bool)
        timestamp_level   = await context.render_variable(self.config.timestamp_level)
        span              = await context.render_variable(self.config.span) if self.config.span is not None else None

        return {
            "language":          language,
            "return_timestamps": return_timestamps,
            "timestamp_level":   timestamp_level,
            "span":              span,
        }

    @abstractmethod
    async def _transcribe_batch(
        self,
        audios: List[MediaSource],
        params: Dict[str, Any],
        streaming: bool,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Union[str, AsyncIterator[str], List[Dict[str, Any]], AsyncIterator[Dict[str, Any]]]]:
        pass
