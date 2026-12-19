from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import FaceEmbeddingModelActionConfig
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.variable.atomic import AtomicList
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from ...base import ComponentActionContext, ModelTaskComponentAction, ModelTaskDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    import torch

class FaceEmbedding(AtomicList):
    def __log__(self) -> str:
        return f"<FaceEmbedding dim={len(self)}>"

class FaceEmbeddingTaskAction(ModelTaskComponentAction):
    config: FaceEmbeddingModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: FaceEmbeddingModelActionConfig,
        driver: ModelTaskDriver,
        device: Optional[torch.device]
    ):
        super().__init__(owner, config, driver)

        self.device: Optional[torch.device] = device

    async def run(self, context: ComponentActionContext) -> Any:
        image      = await context.render_image(self.config.image)
        batch_size = await context.render_variable(self.config.batch_size)

        params = await self._resolve_params(context)

        is_single_input  = not isinstance(image, (list, StreamIterator, AsyncIterator))
        is_direct_output = not self.config.output or self.config.output == "${result}"

        if isinstance(image, (StreamIterator, AsyncIterator)):
            async def _stream_output_generator():
                async for batch_images in BatchSourceIterator(image, batch_size=batch_size or 1):
                    batch_results = await self._embed_batch(batch_images, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(image, StreamChunkIterator) and image.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[Dict[str, Any]] = []
            async for batch_images in BatchSourceIterator(image, batch_size=batch_size or 1):
                batch_results = await self._embed_batch(batch_images, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        max_detection_count  = await context.render_scalar(self.config.max_detection_count, int)
        face_detection       = await context.render_scalar(self.config.params.face_detection, bool)
        alignment            = await context.render_scalar(self.config.params.alignment, bool)
        normalize_embeddings = await context.render_scalar(self.config.params.normalize_embeddings, bool)
        min_face_size        = await context.render_scalar(self.config.params.min_face_size, int)

        if max_detection_count < 0:
            raise ValueError(f"'max_detection_count' must be >= 0, got {max_detection_count}")

        return {
            "max_detection_count":  max_detection_count,
            "face_detection":       face_detection,
            "alignment":            alignment,
            "normalize_embeddings": normalize_embeddings,
            "min_face_size":        min_face_size,
        }

    @abstractmethod
    async def _embed_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Dict[str, Any]]:
        pass
