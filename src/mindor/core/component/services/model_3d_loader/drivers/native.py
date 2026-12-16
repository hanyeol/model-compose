from __future__ import annotations

from typing import Optional, Tuple, Dict, List, Any
from mindor.dsl.schema.component import Model3DLoaderComponentConfig, Model3DLoaderDriverType
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import Model3DLoaderActionConfig, NativeModel3DLoaderActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from mindor.core.foundation.streaming.file import FileStreamResource
from mindor.core.foundation.streaming.model_3d import Model3DStreamResource
from mindor.core.foundation.streaming.resolver import resolve_stream_resource
from mindor.core.foundation.streaming.resources import save_stream_to_temporary_file
from mindor.core.utils.files import get_file_extension
from mindor.core.logger import logging
from ..base import Model3DLoaderDriver, register_model_3d_loader_driver
from ..base import ComponentActionContext
from .common import Model3DLoaderAction
import asyncio, warnings

class NativeModel3DLoaderAction(Model3DLoaderAction):
    config: NativeModel3DLoaderActionConfig

    async def _load_batch(
        self,
        sources: List[Any],
        format: Optional[str],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> List[Model3DStreamResource]:
        return await asyncio.gather(*[
            self._load(source, format) for source in sources
        ])

    async def _load(self, source: Any, format: Optional[str]) -> Model3DStreamResource:
        input_path, spooled = await self._resolve_source_path(source, format)
        detected_format = get_file_extension(input_path)

        if format and detected_format and format != detected_format:
            warnings.warn(
                f"model-3d-loader.format is an input hint (set to '{format}'), "
                f"but the source's extension indicates '{detected_format}'. The loader "
                f"will NOT re-encode; chain `model-3d-converter` to change the output format.",
                DeprecationWarning,
                stacklevel=2,
            )

        if detected_format:
            format = detected_format

        logging.debug("Loading 3D model from '%s' (format=%s)", input_path, format)

        return Model3DStreamResource(
            FileStreamResource(input_path, auto_delete=spooled),
            format=format,
        )

    async def _resolve_source_path(self, source: Any, format: Optional[str]) -> Tuple[str, bool]:
        stream = await resolve_stream_resource(source)

        if isinstance(stream, FileStreamResource):
            return stream.path, False

        extension = get_file_extension(stream.filename) if stream.filename else format
        spooled_path = await save_stream_to_temporary_file(stream, extension=extension)

        return spooled_path, True

@register_model_3d_loader_driver(Model3DLoaderDriverType.NATIVE)
class NativeModel3DLoaderDriver(Model3DLoaderDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    async def _run(self, action: Model3DLoaderActionConfig, context: ComponentActionContext) -> Any:
        return await NativeModel3DLoaderAction(
            self.owner,
            action
        ).run(context)
