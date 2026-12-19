from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Union, Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import MusicSourceSeparationModelActionConfig
from mindor.dsl.schema.component import ModelPrecision
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from ...base import ComponentActionContext, ModelTaskComponentAction, ModelTaskDriver

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    import torch

class MusicSourceSeparationTaskAction(ModelTaskComponentAction):
    config: MusicSourceSeparationModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: MusicSourceSeparationModelActionConfig,
        driver: ModelTaskDriver,
        device: Optional[torch.device],
        precision: Optional[ModelPrecision] = None,
    ):
        super().__init__(owner, config, driver)

        self.device: Optional[torch.device] = device
        self.precision: Optional[ModelPrecision] = precision

    async def run(self, context: ComponentActionContext) -> Any:
        audio      = await context.render_audio(self.config.audio)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(context)

        is_single_input  = not isinstance(audio, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(audio, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_audios in BatchSourceIterator(audio, batch_size=batch_size or 1):
                    batch_results = await self._separate_batch(batch_audios, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(audio, StreamChunkIterator) and audio.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[Any] = []
            async for batch_audios in BatchSourceIterator(audio, batch_size=batch_size or 1):
                batch_results = await self._separate_batch(batch_audios, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        stems       = await context.render_variable(self.config.params.stems)
        sample_rate = await context.render_scalar(self.config.params.sample_rate, int)
        overlap     = await context.render_scalar(self.config.params.overlap, float)

        if isinstance(stems, str):
            stems = [ stem.strip() for stem in stems.split(",") if stem.strip() ]

        # None (or an empty list) is a sentinel that lets each driver default to
        # every stem its model exposes.
        return {
            "stems":       list(stems) if stems else None,
            "sample_rate": sample_rate,
            "overlap":     overlap,
        }

    @abstractmethod
    async def _separate_batch(
        self,
        audios: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Any]:
        pass
