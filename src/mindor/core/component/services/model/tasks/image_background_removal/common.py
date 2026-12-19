from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Dict, List, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import ImageBackgroundRemovalModelActionConfig, BackgroundRemovalOutputFormat
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from ...base import ComponentActionContext, ModelTaskComponentAction, ModelTaskDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    import torch

class ImageBackgroundRemovalTaskAction(ModelTaskComponentAction):
    config: ImageBackgroundRemovalModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: ImageBackgroundRemovalModelActionConfig,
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
                    batch_results = await self._predict_batch(batch_images, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(image, StreamChunkIterator) and image.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[PILImage.Image] = []
            async for batch_images in BatchSourceIterator(image, batch_size=batch_size or 1):
                batch_results = await self._predict_batch(batch_images, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        format = await context.render_variable(self.config.format)

        try:
            format = BackgroundRemovalOutputFormat(format)
        except ValueError:
            raise ValueError(f"Unsupported format for image-background-removal: {format!r}")

        return {
            "format": format,
        }

    def _render_output(self, image: PILImage.Image, mask: PILImage.Image, format: BackgroundRemovalOutputFormat) -> PILImage.Image:
        mask = mask.resize(image.size, PILImage.Resampling.BILINEAR) if mask.size != image.size else mask

        if format == BackgroundRemovalOutputFormat.CUTOUT:
            cutout = image.convert("RGBA")
            cutout.putalpha(mask)

            return cutout

        if format == BackgroundRemovalOutputFormat.MASK:
            return mask

        raise ValueError(f"Unsupported output format: {format}")

    @abstractmethod
    async def _predict_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        pass
