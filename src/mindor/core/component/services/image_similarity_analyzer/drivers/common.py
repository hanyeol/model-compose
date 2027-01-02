from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, Dict, List, Any
from abc import abstractmethod
from mindor.dsl.schema.action import ImageSimilarityAnalyzerActionConfig, ImageSimilarityRegionConfig
from mindor.core.foundation.cancellation import CancellationToken
from ....action.base import ComponentAction
from ..base import ComponentActionContext

if TYPE_CHECKING:
    from PIL import Image as PILImage

class ImageSimilarityAnalyzerAction(ComponentAction):
    config: ImageSimilarityAnalyzerActionConfig

    async def run(self, context: ComponentActionContext) -> Any:
        image           = await context.render_image(self.config.image)
        reference       = await context.render_image(self.config.reference)
        image_depth     = await context.render_image(self.config.image_depth)
        reference_depth = await context.render_image(self.config.reference_depth)

        params = await self._resolve_params(context)

        if isinstance(image, list) or isinstance(reference, list):
            raise ValueError("image-similarity-analyzer takes a single image/reference pair per action call.")

        if (image_depth is None) != (reference_depth is None):
            raise ValueError("image_depth and reference_depth must be provided together.")

        is_direct_output = not self.config.output or self.config.output == "${result}"

        result = await self._analyze(image, reference, image_depth, reference_depth, params, context.cancellation_token)
        context.register_source("result", result)

        return (await context.render_variable(self.config.output)) if not is_direct_output else result

    async def _resolve_params(self, context: ComponentActionContext) -> Dict[str, Any]:
        regions           = await self._resolve_regions(context)
        align             = await context.render_scalar(self.config.align, bool, False)
        goal_score        = await context.render_scalar(self.config.goal_score, int)
        min_region_area   = await context.render_scalar(self.config.min_region_area, int, None)
        max_region_count  = await context.render_scalar(self.config.max_region_count, int, None)
        return_mask       = await context.render_scalar(self.config.return_mask, bool, False)
        return_hotspots   = await context.render_scalar(self.config.return_hotspots, bool, False)
        max_hotspot_count = await context.render_scalar(self.config.max_hotspot_count, int)
        return_chart      = await context.render_scalar(self.config.return_chart, bool, False)

        if not 0 <= goal_score <= 100:
            raise ValueError(f"goal_score must be between 0 and 100, got {goal_score}.")

        if min_region_area is not None and min_region_area < 0:
            raise ValueError(f"min_region_area must be non-negative, got {min_region_area}.")

        if max_region_count is not None and max_region_count <= 0:
            raise ValueError(f"max_region_count must be positive, got {max_region_count}.")

        if max_hotspot_count <= 0:
            raise ValueError(f"max_hotspot_count must be positive, got {max_hotspot_count}.")

        return {
            "regions":           regions,
            "align":             align,
            "goal_score":        goal_score,
            "min_region_area":   min_region_area,
            "max_region_count":  max_region_count,
            "return_mask":       return_mask,
            "return_hotspots":   return_hotspots,
            "max_hotspot_count": max_hotspot_count,
            "return_chart":      return_chart,
        }

    async def _resolve_regions(self, context: ComponentActionContext) -> Optional[List[Dict[str, Any]]]:
        regions = await context.render_variable(self.config.regions)

        if regions is None:
            return None

        return [ self._resolve_region(region) for region in regions ]

    def _resolve_region(self, region: Dict[str, Any]) -> Dict[str, Any]:
        polygon = region["polygon"]

        if len(polygon) < 3:
            raise ValueError(f"Region polygon must have at least 3 vertices, got {len(polygon)}.")

        part_colors  = list(region.get("part_colors") or [])
        other_colors = list(region.get("other_colors") or [])

        if part_colors and not other_colors:
            raise ValueError("Region with `part_colors` also requires `other_colors` to discriminate the part.")

        return {
            "name":         region.get("name"),
            "polygon":      [ (float(vertex[0]), float(vertex[1])) for vertex in polygon ],
            "part_colors":  part_colors,
            "other_colors": other_colors,
            "blur":         float(region.get("blur", 6.0)),
        }

    @abstractmethod
    async def _analyze(
        self,
        image: PILImage.Image,
        reference: PILImage.Image,
        image_depth: Optional[PILImage.Image],
        reference_depth: Optional[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Dict[str, Any]:
        pass
