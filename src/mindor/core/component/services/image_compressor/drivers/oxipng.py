from __future__ import annotations

from typing import Optional, Dict, List, Any, Union, Tuple
from mindor.dsl.schema.component import ImageCompressorComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ImageCompressorActionConfig
from ..base import ImageCompressorDriver, ImageCompressorDriverType, register_image_compressor_driver
from ..base import ComponentActionContext
from .common import ImageCompressorAction
from PIL import Image as PILImage

class OxipngImageCompressorAction(ImageCompressorAction):
    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        strip_metadata = await context.render_scalar(self.config.strip_metadata, bool)
        level          = await context.render_scalar(self.config.level, int)

        return {
            "strip_metadata": strip_metadata,
            "level":          level,
        }

    async def _compress(self, image: PILImage.Image, params: Dict[str, Any]) -> bytes:
        def _compress() -> bytes:
            import oxipng

            # Encode losslessly first so oxipng has a valid PNG to optimize.
            # Preserve metadata at this stage; oxipng strips it below when requested.
            input_png = self._encode_png_lossless(image, compress_level=6, strip_metadata=False)

            if params["strip_metadata"]:
                strip = oxipng.StripChunks.safe()
            else:
                strip = oxipng.StripChunks.none()

            return oxipng.optimize_from_memory(input_png, level=params["level"], strip=strip)

        return await self._run_in_executor(_compress)

@register_image_compressor_driver(ImageCompressorDriverType.OXIPNG)
class OxipngImageCompressorDriver(ImageCompressorDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "pyoxipng" ]

    async def _run(self, action: ImageCompressorActionConfig, context: ComponentActionContext) -> Any:
        return await OxipngImageCompressorAction(
            self.owner,
            action
        ).run(context)
