from __future__ import annotations

from typing import Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import Model3DConverterActionConfig
from mindor.dsl.schema.common.model_3d import Model3DFormat
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.streaming.model_3d import Model3DStreamResource
from mindor.core.foundation.streaming.media import MediaSource
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from ..base import ComponentActionContext
from ....action.base import ComponentAction

class Model3DConverterAction(ComponentAction):
    config: Model3DConverterActionConfig

    async def run(self, context: ComponentActionContext) -> Any:
        model_3d   = await context.render_model_3d(self.config.model_3d)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(context)

        is_single_input  = not isinstance(model_3d, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(model_3d, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_models in BatchSourceIterator(model_3d, batch_size=batch_size or 1):
                    batch_results = await self._convert_batch(batch_models, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(model_3d, StreamChunkIterator) and model_3d.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results = []
            async for batch_models in BatchSourceIterator(model_3d, batch_size=batch_size or 1):
                batch_results = await self._convert_batch(batch_models, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        format      = await context.render_scalar(self.config.format, str, "glb")
        min_opacity = await context.render_scalar(self.config.min_opacity, float, 0.0)

        try:
            format = Model3DFormat(format)
        except ValueError:
            raise ValueError(f"Unsupported format for model-3d-converter: {format!r}")

        return {
            "format": format,
            "min_opacity": min_opacity,
        }

    @abstractmethod
    async def _convert_batch(
        self,
        models: List[MediaSource],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Model3DStreamResource]:
        pass
