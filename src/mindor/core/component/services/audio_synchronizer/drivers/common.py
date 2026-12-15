from __future__ import annotations

from typing import Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import AudioSynchronizerActionConfig
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.variable.media import MediaArrayValue
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from ....action.base import ComponentAction
from ..base import ComponentActionContext

class AudioSynchronizerAction(ComponentAction):
    config: AudioSynchronizerActionConfig

    async def run(self, context: ComponentActionContext) -> Any:
        sources    = await context.render_media_array(self.config.sources, single_as_array=True)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(context)

        is_single_input  = isinstance(sources, MediaArrayValue) and sources.is_single
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(sources, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_sources in BatchSourceIterator(sources, batch_size=batch_size or 1):
                    batch_results = await self._synchronize_batch(batch_sources, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(sources, StreamChunkIterator) and sources.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[List[Dict[str, Any]]] = []
            async for batch_sources in BatchSourceIterator(sources, batch_size=batch_size or 1):
                batch_results = await self._synchronize_batch(batch_sources, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        sample_rate          = await context.render_scalar(self.config.sample_rate, int)
        window_length        = await context.render_scalar(self.config.window_length, "time")
        step_length          = await context.render_scalar(self.config.step_length, "time")
        min_segment_duration = await context.render_scalar(self.config.min_segment_duration, "time")
        max_offset           = await context.render_scalar(self.config.max_offset, "time")
        offset_tolerance     = await context.render_scalar(self.config.offset_tolerance, "time")
        min_peak_ratio       = await context.render_scalar(self.config.min_peak_ratio, float)
        merge_gap            = await context.render_scalar(self.config.merge_gap, "time")

        return {
            "sample_rate":          sample_rate,
            "window_length":        window_length,
            "step_length":          step_length,
            "min_segment_duration": min_segment_duration,
            "max_offset":           max_offset,
            "offset_tolerance":     offset_tolerance,
            "min_peak_ratio":       min_peak_ratio,
            "merge_gap":            merge_gap,
        }

    @abstractmethod
    async def _synchronize_batch(
        self,
        sources: List[MediaArrayValue],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[List[Dict[str, Any]]]:
        pass
