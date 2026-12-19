from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Literal, Optional, Dict, List, Tuple, Any
from collections.abc import AsyncIterator
from abc import abstractmethod
from mindor.dsl.schema.action import ImageUpscalingModelActionConfig, ColorFormat
from mindor.core.foundation.streaming.iterators import StreamIterator, StreamChunkIterator
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.utils.iterators import BatchSourceIterator
from mindor.core.utils.image import compose_with_alpha, has_alpha
from mindor.core.logger import logging
from ...base import ComponentActionContext, ModelTaskComponentAction, ModelTaskDriver
from PIL import Image as PILImage

if TYPE_CHECKING:
    from mindor.core.component.base import ComponentService
    import torch

_RESAMPLE_MAP = {
    "bicubic": PILImage.Resampling.BICUBIC,
    "lanczos": PILImage.Resampling.LANCZOS,
}

class ImageUpscalingTaskAction(ModelTaskComponentAction):
    config: ImageUpscalingModelActionConfig

    def __init__(
        self,
        owner: ComponentService,
        config: ImageUpscalingModelActionConfig,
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
                    batch_results = await self._process_batch(batch_images, params, context.cancellation_token)
                    for result in batch_results:
                        context.register_source("result", result)
                        yield (await context.render_variable(self.config.output)) if not is_direct_output else result

            if isinstance(image, StreamChunkIterator) and image.is_fragmented:
                return StreamChunkIterator(_stream_output_generator(), is_fragmented=True)

            return _stream_output_generator()
        else:
            results: List[PILImage.Image] = []
            async for batch_images in BatchSourceIterator(image, batch_size=batch_size or 1):
                batch_results = await self._process_batch(batch_images, params, context.cancellation_token)
                results.extend(batch_results)

            result = results[0] if is_single_input else results
            context.register_source("result", result)

            return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _process_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        alphas = [ image.convert("RGBA").split()[-1] if has_alpha(image) else None for image in images ]
        images = [ self._normalize_image(image, params["color_format"]) for image in images ]

        images = await self._upscale_batch(images, params, cancellation_token)

        results: List[PILImage.Image] = []

        for image, alpha in zip(images, alphas):
            if alpha is not None:
                results.append(compose_with_alpha(image, alpha))
            else:
                results.append(image)

        return results

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        color_format = await context.render_variable(self.config.color_format)

        try:
            color_format = ColorFormat(color_format)
        except ValueError:
            raise ValueError(f"Unsupported color format: {color_format}")

        return {
            "color_format": color_format,
        }

    def _normalize_image(self, image: PILImage.Image, color_format: ColorFormat) -> PILImage.Image:
        if color_format == ColorFormat.RGB:
            return image.convert("RGB")

        if color_format == ColorFormat.BGR:
            r, g, b = image.convert("RGB").split()
            return PILImage.merge("RGB", (b, g, r))

        raise ValueError(f"Unsupported color format: {color_format}")

    def _downsample_image(self, image: PILImage.Image, method: Literal[ "lanczos", "bicubic" ], scale: int = 4) -> PILImage.Image:
        downsample_size = (max(1, image.size[0] // scale), max(1, image.size[1] // scale))

        if method not in _RESAMPLE_MAP:
            logging.warning(f"Unsupported downsample method: {method}. fallback to 'lanczos' method")
            resample = PILImage.Resampling.LANCZOS
        else:
            resample = _RESAMPLE_MAP[method]

        return image.resize(downsample_size, resample)

    @abstractmethod
    async def _upscale_batch(
        self,
        images: List[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[PILImage.Image]:
        pass
