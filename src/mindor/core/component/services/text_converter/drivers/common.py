from __future__ import annotations

from typing import Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import TextConverterActionConfig
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.utils.iterators import BatchSourceIterator
from mindor.core.logger import logging
from ..base import ComponentActionContext
from ....action.base import ComponentAction
import asyncio

class TextConverterAction(ComponentAction):
    config: TextConverterActionConfig

    async def run(self, context: ComponentActionContext) -> Any:
        text       = await context.render_text(self.config.text)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(context)

        is_single_input  = not isinstance(text, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(text, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_texts in BatchSourceIterator(text, batch_size=batch_size or 1):
                    batch_results = await self._process_batch(batch_texts, params)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(text, StreamChunkIterator) and text.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results = []
            async for batch_texts in BatchSourceIterator(text, batch_size=batch_size or 1):
                batch_results = await self._process_batch(batch_texts, params)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _process_batch(self, texts: List[Optional[str]], params: Dict[str, Any]) -> List[Optional[str]]:
        async def _process(text: Optional[str]) -> Optional[str]:
            if text is None:
                logging.debug("Text converter skipped because no text was provided.")
                return None

            return await self._convert(text, params)

        return await asyncio.gather(*[ _process(text) for text in texts ])

    @abstractmethod
    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def _convert(self, text: str, params: Dict[str, Any]) -> str:
        pass
