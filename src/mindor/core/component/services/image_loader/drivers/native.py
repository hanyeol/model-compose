from __future__ import annotations

from typing import Optional, Dict, List, Any
from mindor.dsl.schema.component import ImageLoaderComponentConfig, ImageLoaderDriverType
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ImageLoaderActionConfig, NativeImageLoaderActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.image import ImageStreamResource
from mindor.core.foundation.streaming.resolver import resolve_stream_resource
from mindor.core.foundation.streaming.resources import read_stream_to_buffer
from mindor.core.utils.files import get_file_extension
from mindor.core.logger import logging
from ..base import ImageLoaderDriver, register_image_loader_driver
from ..base import ComponentActionContext
from .common import ImageLoaderAction
import asyncio, io, warnings

class NativeImageLoaderAction(ImageLoaderAction):
    config: NativeImageLoaderActionConfig

    async def _load_batch(
        self,
        sources: List[Any],
        format: Optional[str],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[ImageStreamResource]:
        return await asyncio.gather(*[
            self._load(source, format) for source in sources
        ])

    async def _load(self, source: Any, format: Optional[str]) -> ImageStreamResource:
        stream = await resolve_stream_resource(source)
        filename = stream.filename
        detected_format = get_file_extension(filename) if filename else None

        if format and detected_format and format != detected_format:
            warnings.warn(
                f"image-loader.format is an input hint (set to '{format}'), "
                f"but the source's extension indicates '{detected_format}'. The loader "
                f"will NOT re-encode; chain `image-compressor` or `image-processor` "
                f"to change the output format.",
                DeprecationWarning,
                stacklevel=2,
            )

        if detected_format:
            format = detected_format

        buffer = await read_stream_to_buffer(stream)
        image = await asyncio.to_thread(self._decode_image, buffer)

        logging.debug("Loaded image from '%s' (format=%s, size=%dx%d)", filename, format, image.width, image.height)

        return ImageStreamResource(image, format=format, filename=filename)

    @staticmethod
    def _decode_image(buffer: io.BytesIO):
        from PIL import Image as PILImage

        image = PILImage.open(buffer)
        image.load()

        return image

@register_image_loader_driver(ImageLoaderDriverType.NATIVE)
class NativeImageLoaderDriver(ImageLoaderDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    async def _run(self, action: ImageLoaderActionConfig, context: ComponentActionContext) -> Any:
        return await NativeImageLoaderAction(
            self.owner,
            action
        ).run(context)
