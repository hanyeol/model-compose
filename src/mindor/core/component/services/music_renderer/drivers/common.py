from __future__ import annotations

from typing import Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import MusicRendererActionConfig
from mindor.core.foundation.streaming.audio import PcmStreamResource
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from ....action.base import ComponentAction
from ..base import ComponentActionContext

class MusicRendererAction(ComponentAction):
    config: MusicRendererActionConfig

    async def run(self, context: ComponentActionContext) -> Any:
        score      = await self._prepare_input(context)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(context)

        is_single_input  = not isinstance(score, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(score, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_scores in BatchSourceIterator(score, batch_size=batch_size or 1):
                    batch_results = await self._render_batch(batch_scores, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(score, StreamChunkIterator) and score.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[PcmStreamResource] = []
            async for batch_scores in BatchSourceIterator(score, batch_size=batch_size or 1):
                batch_results = await self._render_batch(batch_scores, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _prepare_input(self, context: ComponentActionContext) -> Any:
        return await context.render_variable(self.config.score)

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        instrument  = await context.render_scalar(self.config.instrument, str, None)
        sample_rate = await context.render_scalar(self.config.sample_rate, int, 44100)
        channels    = await context.render_scalar(self.config.channels, int, 2)
        gain        = await context.render_scalar(self.config.gain, float, 0.5)
        tail        = await context.render_scalar(self.config.tail, "time", 2.0)

        if sample_rate <= 0:
            raise ValueError(f"sample_rate must be positive, got {sample_rate}.")

        if channels not in (1, 2):
            raise ValueError(f"channels must be 1 or 2, got {channels}.")

        if tail < 0.0:
            raise ValueError(f"tail must be non-negative, got {tail}.")

        return {
            "instrument":  instrument,
            "sample_rate": sample_rate,
            "channels":    channels,
            "gain":        gain,
            "tail":        tail,
        }

    @abstractmethod
    async def _render_batch(
        self,
        scores: List[Any],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PcmStreamResource]:
        pass
