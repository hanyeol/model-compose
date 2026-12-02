from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Optional, Union, Dict, List, Tuple, Any
from mindor.dsl.schema.component import ImageProcessorComponentConfig
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import (
    ImageProcessorActionConfig,
    NativeImageProcessorActionMethod,
    ImageScaleMode,
    FlipDirection,
    ImageConcatMode,
    ImagePositionAnchor,
    MosaicMode,
)
from mindor.core.foundation.streaming.iterators import StreamIterator
from mindor.core.foundation.variable.image import ImageArrayValue
from ..base import ImageProcessorDriver, ImageProcessorDriverType, register_image_processor_driver
from ..base import ComponentActionContext
from .common import ImageProcessorAction
from PIL import Image as PILImage, ImageFilter, ImageEnhance, ImageDraw, ImageChops
import math

class NativeImageProcessorAction(ImageProcessorAction):
    async def _prepare_input(self, method: NativeImageProcessorActionMethod, context: ComponentActionContext) -> Any:
        if method in (NativeImageProcessorActionMethod.CONCAT, NativeImageProcessorActionMethod.MERGE):
            return await context.render_image_array(self.config.image)

        return await context.render_image(self.config.image)

    async def _resolve_params(self, method: NativeImageProcessorActionMethod, context: ComponentActionContext) -> Dict[str, Any]:
        if method == NativeImageProcessorActionMethod.RESIZE:
            width      = await context.render_scalar(self.config.width, int)
            height     = await context.render_scalar(self.config.height, int)
            scale_mode = await context.render_variable(self.config.scale_mode)

            if width is None and height is None:
                raise ValueError("At least one of 'width' or 'height' must be specified for 'resize' method")

            try:
                scale_mode = ImageScaleMode(scale_mode)
            except ValueError:
                raise ValueError(f"Invalid scale_mode: {scale_mode}")

            return { "width": width, "height": height, "scale_mode": scale_mode }

        if method == NativeImageProcessorActionMethod.CROP:
            x      = await context.render_scalar(self.config.x, int)
            y      = await context.render_scalar(self.config.y, int)
            width  = await context.render_scalar(self.config.width, int)
            height = await context.render_scalar(self.config.height, int)

            if x is None or y is None or width is None or height is None:
                raise ValueError("'x', 'y', 'width', and 'height' must all be specified for 'crop' method")

            return { "x": x, "y": y, "width": width, "height": height }

        if method == NativeImageProcessorActionMethod.ROTATE:
            angle  = await context.render_scalar(self.config.angle, float)
            expand = await context.render_scalar(self.config.expand, bool)

            if angle is None:
                raise ValueError("'angle' must be specified for 'rotate' method")

            return { "angle": angle, "expand": expand }

        if method == NativeImageProcessorActionMethod.FLIP:
            direction = await context.render_variable(self.config.direction)

            if direction is None:
                raise ValueError("'direction' must be specified for 'flip' method")

            try:
                direction = FlipDirection(direction)
            except ValueError:
                raise ValueError(f"Invalid flip direction: {direction}")

            return { "direction": direction }

        if method == NativeImageProcessorActionMethod.GRAYSCALE:
            return {}

        if method == NativeImageProcessorActionMethod.FILL:
            color  = await context.render_scalar(self.config.color, "color")
            x      = await context.render_scalar(self.config.x, int)
            y      = await context.render_scalar(self.config.y, int)
            width  = await context.render_scalar(self.config.width, int)
            height = await context.render_scalar(self.config.height, int)

            if any(value is not None for value in (x, y, width, height)) and any(value is None for value in (x, y, width, height)):
                raise ValueError("'x', 'y', 'width', and 'height' must all be specified together, or all omitted to fill the whole image.")

            return { "color": color, "x": x, "y": y, "width": width, "height": height }

        if method == NativeImageProcessorActionMethod.BLUR:
            radius = await context.render_scalar(self.config.radius, float)

            if radius is None:
                raise ValueError("'radius' must be specified for 'blur' method")

            return { "radius": radius }

        if method == NativeImageProcessorActionMethod.SHARPEN:
            factor = await context.render_scalar(self.config.factor, float)

            if factor is None:
                raise ValueError("'factor' must be specified for 'sharpen' method")

            return { "factor": factor }

        if method == NativeImageProcessorActionMethod.ADJUST_COLOR:
            brightness = await context.render_scalar(self.config.brightness, float)
            contrast   = await context.render_scalar(self.config.contrast,   float)
            saturation = await context.render_scalar(self.config.saturation, float)
            gamma      = await context.render_scalar(self.config.gamma,      float)
            hue        = await context.render_scalar(self.config.hue,        float)

            if gamma is not None and gamma <= 0:
                raise ValueError("'gamma' must be positive for 'adjust-color' method")

            return {
                "brightness": brightness,
                "contrast":   contrast,
                "saturation": saturation,
                "gamma":      gamma,
                "hue":        hue,
            }

        if method == NativeImageProcessorActionMethod.ADJUST_BRIGHTNESS:
            factor = await context.render_scalar(self.config.factor, float)

            if factor is None:
                raise ValueError("'factor' must be specified for 'adjust-brightness' method")

            return { "factor": factor }

        if method == NativeImageProcessorActionMethod.ADJUST_CONTRAST:
            factor = await context.render_scalar(self.config.factor, float)

            if factor is None:
                raise ValueError("'factor' must be specified for 'adjust-contrast' method")

            return { "factor": factor }

        if method == NativeImageProcessorActionMethod.ADJUST_SATURATION:
            factor = await context.render_scalar(self.config.factor, float)

            if factor is None:
                raise ValueError("'factor' must be specified for 'adjust-saturation' method")

            return { "factor": factor }

        if method == NativeImageProcessorActionMethod.ADJUST_GAMMA:
            gamma = await context.render_scalar(self.config.gamma, float)

            if gamma is None or gamma <= 0:
                raise ValueError("'gamma' must be a positive number for 'adjust-gamma' method")

            return { "gamma": gamma }

        if method == NativeImageProcessorActionMethod.ADJUST_HUE:
            hue = await context.render_scalar(self.config.hue, float)

            if hue is None:
                raise ValueError("'hue' must be specified for 'adjust-hue' method")

            return { "hue": hue }

        if method == NativeImageProcessorActionMethod.CONCAT:
            mode       = await context.render_variable(self.config.mode)
            columns    = await context.render_scalar(self.config.columns, int)
            rows       = await context.render_scalar(self.config.rows, int)
            spacing    = await context.render_scalar(self.config.spacing, int)
            background = await context.render_scalar(self.config.background, "color")

            try:
                mode = ImageConcatMode(mode)
            except ValueError:
                raise ValueError(f"Invalid concat mode: {mode}")

            return {
                "mode":       mode,
                "columns":    columns,
                "rows":       rows,
                "spacing":    spacing or 0,
                "background": background,
            }

        if method == NativeImageProcessorActionMethod.MERGE:
            anchor     = await context.render_variable(self.config.anchor)
            background = await context.render_scalar(self.config.background, "color")

            try:
                anchor = ImagePositionAnchor(anchor)
            except ValueError:
                raise ValueError(f"Invalid anchor: {anchor}")

            return {
                "anchor":     anchor,
                "background": background,
            }

        if method == NativeImageProcessorActionMethod.OVERLAY:
            overlay        = await context.render_image(self.config.overlay)
            x              = await context.render_scalar(self.config.x, int)
            y              = await context.render_scalar(self.config.y, int)
            width          = await context.render_scalar(self.config.width, int)
            height         = await context.render_scalar(self.config.height, int)
            anchor         = await context.render_variable(self.config.anchor)
            opacity        = await context.render_scalar(self.config.opacity, float)
            feather_radius = await context.render_scalar(self.config.feather_radius, int)
            feather_scale  = await context.render_scalar(self.config.feather_scale, float)

            if isinstance(overlay, (list, StreamIterator, AsyncIterator)):
                raise ValueError("'overlay' must resolve to a single image, not a batch or stream")

            if x is None or y is None:
                raise ValueError("'x' and 'y' must be specified for 'overlay' method")

            try:
                anchor = ImagePositionAnchor(anchor)
            except ValueError:
                raise ValueError(f"Invalid overlay anchor: {anchor}")

            if not 0.0 <= opacity <= 1.0:
                raise ValueError(f"'opacity' must be between 0.0 and 1.0, got {opacity}")

            if feather_radius is not None and feather_scale is not None:
                raise ValueError("'feather_radius' and 'feather_scale' are mutually exclusive; specify only one.")

            if feather_radius is None and feather_scale is None:
                feather_radius = 0

            if feather_radius is not None and feather_radius < 0:
                raise ValueError(f"'feather_radius' must be >= 0, got {feather_radius}")

            if feather_scale is not None and not 0.0 <= feather_scale <= 0.5:
                raise ValueError(f"'feather_scale' must be in [0.0, 0.5], got {feather_scale}")

            return {
                "overlay":        overlay,
                "x":              x,
                "y":              y,
                "width":          width,
                "height":         height,
                "anchor":         anchor,
                "opacity":        opacity,
                "feather_radius": feather_radius,
                "feather_scale":  feather_scale,
            }

        if method == NativeImageProcessorActionMethod.MOSAIC:
            mode           = await context.render_variable(self.config.mode)
            x              = await context.render_scalar(self.config.x, int)
            y              = await context.render_scalar(self.config.y, int)
            width          = await context.render_scalar(self.config.width, int)
            height         = await context.render_scalar(self.config.height, int)
            block_size     = await context.render_scalar(self.config.block_size, int)
            block_scale    = await context.render_scalar(self.config.block_scale, float)
            min_block_size = await context.render_scalar(self.config.min_block_size, int)
            max_block_size = await context.render_scalar(self.config.max_block_size, int)
            blur_radius    = await context.render_scalar(self.config.blur_radius, float)
            corner_radius  = await context.render_scalar(self.config.corner_radius, int)
            corner_scale   = await context.render_scalar(self.config.corner_scale, float)

            try:
                mode = MosaicMode(mode)
            except ValueError:
                raise ValueError(f"Invalid mosaic mode: {mode}")

            if any(value is not None for value in (x, y, width, height)) and any(value is None for value in (x, y, width, height)):
                raise ValueError("'x', 'y', 'width', and 'height' must all be specified together, or all omitted to apply to the whole image.")

            if block_size is not None and block_scale is not None:
                raise ValueError("'block_size' and 'block_scale' are mutually exclusive; specify only one.")

            if block_size is None and block_scale is None:
                block_size = 16

            if block_size is not None and block_size < 1:
                raise ValueError(f"'block_size' must be >= 1, got {block_size}")

            if block_scale is not None and not 0.0 < block_scale <= 1.0:
                raise ValueError(f"'block_scale' must be in (0.0, 1.0], got {block_scale}")

            if min_block_size < 1:
                raise ValueError(f"'min_block_size' must be >= 1, got {min_block_size}")

            if max_block_size < min_block_size:
                raise ValueError(f"'max_block_size' must be >= 'min_block_size' ({min_block_size}), got {max_block_size}")

            if blur_radius < 0.0:
                raise ValueError(f"'blur_radius' must be >= 0.0, got {blur_radius}")

            if corner_radius is not None and corner_scale is not None:
                raise ValueError("'corner_radius' and 'corner_scale' are mutually exclusive; specify only one.")

            if corner_radius is None and corner_scale is None:
                corner_radius = 0

            if corner_radius is not None and corner_radius < 0:
                raise ValueError(f"'corner_radius' must be >= 0, got {corner_radius}")

            if corner_scale is not None and not 0.0 <= corner_scale <= 0.5:
                raise ValueError(f"'corner_scale' must be in [0.0, 0.5], got {corner_scale}")

            return {
                "mode":           mode,
                "x":              x,
                "y":              y,
                "width":          width,
                "height":         height,
                "block_size":     block_size,
                "block_scale":    block_scale,
                "min_block_size": min_block_size,
                "max_block_size": max_block_size,
                "blur_radius":    blur_radius,
                "corner_radius":  corner_radius,
                "corner_scale":   corner_scale,
            }

        raise ValueError(f"Unsupported image processing action method: {method}")

    async def _process(self, method: NativeImageProcessorActionMethod, image: Union[PILImage.Image, ImageArrayValue], params: Dict[str, Any]) -> PILImage.Image:
        if method == NativeImageProcessorActionMethod.RESIZE:
            return await self._resize(image, params)

        if method == NativeImageProcessorActionMethod.CROP:
            return await self._crop(image, params)

        if method == NativeImageProcessorActionMethod.ROTATE:
            return await self._rotate(image, params)

        if method == NativeImageProcessorActionMethod.FLIP:
            return await self._flip(image, params)

        if method == NativeImageProcessorActionMethod.GRAYSCALE:
            return await self._grayscale(image, params)

        if method == NativeImageProcessorActionMethod.FILL:
            return await self._fill(image, params)

        if method == NativeImageProcessorActionMethod.BLUR:
            return await self._blur(image, params)

        if method == NativeImageProcessorActionMethod.SHARPEN:
            return await self._sharpen(image, params)

        if method == NativeImageProcessorActionMethod.ADJUST_COLOR:
            return await self._adjust_color(image, params)

        if method == NativeImageProcessorActionMethod.ADJUST_BRIGHTNESS:
            return await self._adjust_brightness(image, params)

        if method == NativeImageProcessorActionMethod.ADJUST_CONTRAST:
            return await self._adjust_contrast(image, params)

        if method == NativeImageProcessorActionMethod.ADJUST_SATURATION:
            return await self._adjust_saturation(image, params)

        if method == NativeImageProcessorActionMethod.ADJUST_GAMMA:
            return await self._adjust_gamma(image, params)

        if method == NativeImageProcessorActionMethod.ADJUST_HUE:
            return await self._adjust_hue(image, params)

        if method == NativeImageProcessorActionMethod.CONCAT:
            return await self._concat(await image.collect(), params)

        if method == NativeImageProcessorActionMethod.MERGE:
            return await self._merge(await image.collect(), params)

        if method == NativeImageProcessorActionMethod.OVERLAY:
            return await self._overlay(image, params)

        if method == NativeImageProcessorActionMethod.MOSAIC:
            return await self._mosaic(image, params)

        raise ValueError(f"Unsupported image processing action method: {method}")

    async def _resize(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _resize() -> PILImage.Image:
            scale_mode = params["scale_mode"]
            original_width, original_height = image.size
            target_width  = params["width"]  or original_width
            target_height = params["height"] or original_height

            if scale_mode == ImageScaleMode.FIT:
                new_width, new_height = self._get_size_aspect_fit(target_width, target_height, original_width, original_height)
                return image.resize((new_width, new_height), PILImage.Resampling.LANCZOS)

            if scale_mode == ImageScaleMode.FILL:
                new_width, new_height = self._get_size_aspect_fill(target_width, target_height, original_width, original_height)
                resized = image.resize((new_width, new_height), PILImage.Resampling.LANCZOS)

                crop_box = self._get_center_crop_box(new_width, new_height, target_width, target_height)
                return resized.crop(crop_box)

            return image.resize((target_width, target_height), PILImage.Resampling.LANCZOS)

        return await self._run_in_executor(_resize)

    async def _crop(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _crop() -> PILImage.Image:
            x      = params["x"]
            y      = params["y"]
            width  = params["width"]
            height = params["height"]

            return image.crop((x, y, x + width, y + height))

        return await self._run_in_executor(_crop)

    async def _rotate(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _rotate() -> PILImage.Image:
            return image.rotate(-params["angle"], expand=params["expand"], resample=PILImage.Resampling.BICUBIC)

        return await self._run_in_executor(_rotate)

    async def _flip(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _flip() -> PILImage.Image:
            if params["direction"] == FlipDirection.HORIZONTAL:
                return image.transpose(PILImage.Transpose.FLIP_LEFT_RIGHT)
            else:
                return image.transpose(PILImage.Transpose.FLIP_TOP_BOTTOM)

        return await self._run_in_executor(_flip)

    async def _grayscale(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _grayscale() -> PILImage.Image:
            return image.convert("L")

        return await self._run_in_executor(_grayscale)

    async def _fill(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _fill() -> PILImage.Image:
            x      = params["x"] if params["x"] is not None else 0
            y      = params["y"] if params["y"] is not None else 0
            width  = params["width"]  if params["width"]  is not None else image.width
            height = params["height"] if params["height"] is not None else image.height

            cx1 = max(0, int(x))
            cy1 = max(0, int(y))
            cx2 = min(image.width,  int(x) + int(width))
            cy2 = min(image.height, int(y) + int(height))

            canvas = image.copy()

            if cx2 <= cx1 or cy2 <= cy1:
                return canvas

            ImageDraw.Draw(canvas).rectangle((cx1, cy1, cx2 - 1, cy2 - 1), fill=params["color"])

            return canvas

        return await self._run_in_executor(_fill)

    async def _blur(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _blur() -> PILImage.Image:
            return image.filter(ImageFilter.GaussianBlur(radius=params["radius"]))

        return await self._run_in_executor(_blur)

    async def _sharpen(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _sharpen() -> PILImage.Image:
            return ImageEnhance.Sharpness(image).enhance(params["factor"])

        return await self._run_in_executor(_sharpen)

    async def _adjust_color(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _adjust_color() -> PILImage.Image:
            brightness = params["brightness"]
            contrast   = params["contrast"]
            saturation = params["saturation"]
            gamma      = params["gamma"]
            hue        = params["hue"]

            result = image

            if brightness is not None:
                result = ImageEnhance.Brightness(result).enhance(brightness)

            if contrast is not None:
                result = ImageEnhance.Contrast(result).enhance(contrast)

            if saturation is not None:
                result = ImageEnhance.Color(result).enhance(saturation)

            if gamma is not None:
                result = self._apply_gamma(result, gamma)

            if hue is not None:
                result = self._apply_hue_rotation(result, hue)

            return result

        return await self._run_in_executor(_adjust_color)

    async def _adjust_brightness(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _adjust_brightness() -> PILImage.Image:
            return ImageEnhance.Brightness(image).enhance(params["factor"])

        return await self._run_in_executor(_adjust_brightness)

    async def _adjust_contrast(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _adjust_contrast() -> PILImage.Image:
            return ImageEnhance.Contrast(image).enhance(params["factor"])

        return await self._run_in_executor(_adjust_contrast)

    async def _adjust_saturation(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _adjust_saturation() -> PILImage.Image:
            return ImageEnhance.Color(image).enhance(params["factor"])

        return await self._run_in_executor(_adjust_saturation)

    async def _adjust_gamma(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _adjust_gamma() -> PILImage.Image:
            return self._apply_gamma(image, params["gamma"])

        return await self._run_in_executor(_adjust_gamma)

    async def _adjust_hue(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _adjust_hue() -> PILImage.Image:
            return self._apply_hue_rotation(image, params["hue"])

        return await self._run_in_executor(_adjust_hue)

    async def _concat(self, images: List[Optional[PILImage.Image]], params: Dict[str, Any]) -> PILImage.Image:
        def _concat() -> PILImage.Image:
            mode       = params["mode"]
            spacing    = params["spacing"]
            background = params["background"]

            normalized_images = [ image.convert("RGBA") for image in images if image is not None ]

            if mode == ImageConcatMode.HORIZONTAL:
                return self._concat_horizontal(normalized_images, spacing, background)

            if mode == ImageConcatMode.VERTICAL:
                return self._concat_vertical(normalized_images, spacing, background)

            if mode == ImageConcatMode.GRID:
                return self._concat_grid(normalized_images, params["columns"], params["rows"], spacing, background)

            raise ValueError(f"Unsupported concat mode: {mode}")

        return await self._run_in_executor(_concat)

    async def _merge(self, images: List[Optional[PILImage.Image]], params: Dict[str, Any]) -> PILImage.Image:
        def _merge() -> PILImage.Image:
            anchor     = params["anchor"]
            background = params["background"]

            normalized_images = [ image.convert("RGBA") for image in images if image is not None ]

            max_width  = max(image.width  for image in normalized_images)
            max_height = max(image.height for image in normalized_images)
            canvas     = PILImage.new("RGBA", (max_width, max_height), background)

            anchor_x, anchor_y = self._resolve_anchor_point(anchor, canvas.size)

            for image in normalized_images:
                offset_x, offset_y = self._resolve_anchor_offset(anchor, anchor_x, anchor_y, image.size)
                canvas.alpha_composite(image, (offset_x, offset_y))

            return canvas

        return await self._run_in_executor(_merge)

    async def _overlay(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _overlay() -> PILImage.Image:
            canvas  = image.convert("RGBA")
            overlay = params["overlay"].convert("RGBA")

            if params["width"] is not None or params["height"] is not None:
                if params["width"] is None:
                    height = params["height"]
                    width  = max(1, round(overlay.width * height / overlay.height))
                elif params["height"] is None:
                    width  = params["width"]
                    height = max(1, round(overlay.height * width / overlay.width))
                else:
                    width  = params["width"]
                    height = params["height"]

                overlay = overlay.resize((width, height), PILImage.Resampling.LANCZOS)

            alpha = overlay.split()[3]

            feather_radius = params["feather_radius"]

            if feather_radius is None:
                feather_radius = round(min(overlay.size) * params["feather_scale"])

            if feather_radius > 0:
                feather = PILImage.new("L", overlay.size, 0)
                feather_inset = (
                    feather_radius,
                    feather_radius,
                    max(feather_radius + 1, overlay.width  - feather_radius),
                    max(feather_radius + 1, overlay.height - feather_radius)
                )

                ImageDraw.Draw(feather).rectangle(feather_inset, fill=255)
                feather = feather.filter(ImageFilter.GaussianBlur(radius=feather_radius))
                alpha = ImageChops.multiply(alpha, feather)

            if params["opacity"] < 1.0:
                alpha = alpha.point(lambda a: int(a * params["opacity"]))

            overlay.putalpha(alpha)

            offset_x, offset_y = self._resolve_anchor_offset(params["anchor"], params["x"], params["y"], overlay.size)
            canvas.alpha_composite(overlay, (offset_x, offset_y))

            if image.mode != "RGBA":
                return canvas.convert(image.mode)

            return canvas

        return await self._run_in_executor(_overlay)

    async def _mosaic(self, image: PILImage.Image, params: Dict[str, Any]) -> PILImage.Image:
        def _mosaic() -> PILImage.Image:
            x      = params["x"] if params["x"] is not None else 0
            y      = params["y"] if params["y"] is not None else 0
            width  = params["width"]  if params["width"]  is not None else image.width
            height = params["height"] if params["height"] is not None else image.height
            mode   = params["mode"]

            cx1 = max(0, int(x))
            cy1 = max(0, int(y))
            cx2 = min(image.width,  int(x) + int(width))
            cy2 = min(image.height, int(y) + int(height))

            canvas = image.copy()

            if cx2 <= cx1 or cy2 <= cy1:
                return canvas

            region = canvas.crop((cx1, cy1, cx2, cy2))
            block_size = None

            if mode == MosaicMode.PIXELATE:
                block_size = params["block_size"]

                if block_size is None:
                    block_size = round(min(region.size) * params["block_scale"])
                    block_size = min(params["max_block_size"], max(params["min_block_size"], block_size))

                mosaic = self._mosaic_pixelate(region, block_size)
            elif mode == MosaicMode.BLUR:
                mosaic = region.filter(ImageFilter.GaussianBlur(radius=params["blur_radius"]))
            else:
                raise ValueError(f"Unsupported mosaic mode: {mode}")

            corner_radius = params["corner_radius"]

            if corner_radius is None:
                corner_radius = round(min(region.size) * params["corner_scale"])

            if corner_radius > 0:
                if mode == MosaicMode.PIXELATE:
                    mask = self._blocky_rounded_rectangle_mask(mosaic.size, corner_radius, block_size)
                else:
                    mask = self._rounded_rectangle_mask(mosaic.size, corner_radius)

                canvas.paste(mosaic, (cx1, cy1), mask)
            else:
                canvas.paste(mosaic, (cx1, cy1))

            return canvas

        return await self._run_in_executor(_mosaic)

    def _concat_horizontal(self, images: List[PILImage.Image], spacing: int, background: Tuple[int, int, int, int]) -> PILImage.Image:
        total_width = sum(image.width for image in images) + spacing * (len(images) - 1)
        max_height  = max(image.height for image in images)
        canvas      = PILImage.new("RGBA", (total_width, max_height), background)

        offset_x = 0
        for image in images:
            offset_y = (max_height - image.height) // 2
            canvas.paste(image, (offset_x, offset_y), image)
            offset_x += image.width + spacing

        return canvas

    def _concat_vertical(self, images: List[PILImage.Image], spacing: int, background: Tuple[int, int, int, int]) -> PILImage.Image:
        max_width    = max(image.width for image in images)
        total_height = sum(image.height for image in images) + spacing * (len(images) - 1)
        canvas       = PILImage.new("RGBA", (max_width, total_height), background)

        offset_y = 0
        for image in images:
            offset_x = (max_width - image.width) // 2
            canvas.paste(image, (offset_x, offset_y), image)
            offset_y += image.height + spacing

        return canvas

    def _concat_grid(self, images: List[PILImage.Image], columns: Optional[int], rows: Optional[int], spacing: int, background: Tuple[int, int, int, int]) -> PILImage.Image:
        count = len(images)

        if columns and rows:
            grid_columns, grid_rows = columns, rows
        elif columns:
            grid_columns = columns
            grid_rows    = (count + columns - 1) // columns
        elif rows:
            grid_rows    = rows
            grid_columns = (count + rows - 1) // rows
        else:
            grid_columns = math.ceil(math.sqrt(count))
            grid_rows    = (count + grid_columns - 1) // grid_columns

        cell_width  = max(image.width for image in images)
        cell_height = max(image.height for image in images)
        total_width  = cell_width  * grid_columns + spacing * (grid_columns - 1)
        total_height = cell_height * grid_rows    + spacing * (grid_rows    - 1)
        canvas = PILImage.new("RGBA", (total_width, total_height), background)

        for index, image in enumerate(images):
            if index >= grid_columns * grid_rows:
                break

            column   = index %  grid_columns
            row      = index // grid_columns
            offset_x = column * (cell_width  + spacing) + (cell_width  - image.width ) // 2
            offset_y = row    * (cell_height + spacing) + (cell_height - image.height) // 2
            canvas.paste(image, (offset_x, offset_y), image)

        return canvas

    def _mosaic_pixelate(self, image: PILImage.Image, block_size: int) -> PILImage.Image:
        w, h = image.size
        shrunk_w = max(1, w // block_size)
        shrunk_h = max(1, h // block_size)

        shrunk = image.resize((shrunk_w, shrunk_h), PILImage.Resampling.BILINEAR)
        return shrunk.resize((w, h), PILImage.Resampling.NEAREST)

    def _blocky_rounded_rectangle_mask(self, size: Tuple[int, int], radius: int, block_size: int) -> PILImage.Image:
        width, height = size
        radius = min(max(0, radius), width // 2, height // 2)

        full = PILImage.new("L", size, 0)
        ImageDraw.Draw(full).rounded_rectangle((0, 0, width - 1, height - 1), radius=radius, fill=255)

        cols = max(1, width  // block_size)
        rows = max(1, height // block_size)
        small = full.resize((cols, rows), PILImage.Resampling.NEAREST)

        return small.resize(size, PILImage.Resampling.NEAREST)

    def _rounded_rectangle_mask(self, size: Tuple[int, int], radius: int) -> PILImage.Image:
        width, height = size
        radius = min(radius, width // 2, height // 2)

        mask = PILImage.new("L", size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1), radius=radius, fill=255)

        return mask

    def _resolve_anchor_point(self, anchor: ImagePositionAnchor, size: Tuple[int, int]) -> Tuple[int, int]:
        width, height = size
        vertical, horizontal = anchor.value.split("-") if "-" in anchor.value else (anchor.value, anchor.value)

        x = 0 if horizontal == "left" else width  if horizontal == "right"  else width  // 2
        y = 0 if vertical   == "top"  else height if vertical   == "bottom" else height // 2

        return (x, y)

    def _resolve_anchor_offset(self, anchor: ImagePositionAnchor, x: int, y: int, size: Tuple[int, int]) -> Tuple[int, int]:
        shift_x, shift_y = self._resolve_anchor_point(anchor, size)

        return (x - shift_x, y - shift_y)

    def _get_size_aspect_fit(
        self,
        target_width: int,
        target_height: int,
        original_width: int,
        original_height: int
    ) -> Tuple[int, int]:
        aspect_ratio = original_width / original_height

        height = target_height
        width  = height * aspect_ratio

        if width > target_width:
            width  = target_width
            height = width / aspect_ratio

        return (int(width), int(height))

    def _get_size_aspect_fill(
        self,
        target_width: int,
        target_height: int,
        original_width: int,
        original_height: int
    ) -> Tuple[int, int]:
        aspect_ratio = original_width / original_height

        height = target_height
        width  = height * aspect_ratio

        if width < target_width:
            width  = target_width
            height = width / aspect_ratio

        return (int(width), int(height))

    def _get_center_crop_box(self, image_width: int, image_height: int, target_width: int, target_height: int) -> Tuple[int, int, int, int]:
        left   = (image_width  - target_width ) // 2
        top    = (image_height - target_height) // 2
        right  = left + target_width
        bottom = top + target_height

        return (left, top, right, bottom)

    def _apply_gamma(self, image: PILImage.Image, gamma: float) -> PILImage.Image:
        # Per-channel LUT: out = 255 * (in/255) ** (1/gamma). Build once and
        # apply to the RGB channels only so an alpha band passes through intact.
        inverse = 1.0 / gamma
        table = [ round(255 * (value / 255) ** inverse) for value in range(256) ]

        if image.mode in ("RGBA", "LA"):
            bands = image.split()
            color_bands = [ band.point(table) for band in bands[:-1] ]
            return PILImage.merge(image.mode, (*color_bands, bands[-1]))

        if image.mode in ("RGB", "L"):
            return image.point(table * len(image.getbands()))

        return image.convert("RGB").point(table * 3)

    def _apply_hue_rotation(self, image: PILImage.Image, degrees: float) -> PILImage.Image:
        # Pillow's HSV stores hue as 0..255 (not 0..359). Convert, roll the H
        # channel, convert back. Alpha is preserved by splitting it off first.
        shift = round((degrees % 360) / 360 * 255) & 0xFF

        if image.mode == "RGBA":
            r, g, b, a = image.split()
            rgb = PILImage.merge("RGB", (r, g, b))
            h, s, v = rgb.convert("HSV").split()
            h = h.point(lambda value, shift=shift: (value + shift) & 0xFF)
            rotated = PILImage.merge("HSV", (h, s, v)).convert("RGB")

            return PILImage.merge("RGBA", (*rotated.split(), a))

        source = image if image.mode == "RGB" else image.convert("RGB")
        h, s, v = source.convert("HSV").split()
        h = h.point(lambda value, shift=shift: (value + shift) & 0xFF)

        return PILImage.merge("HSV", (h, s, v)).convert("RGB")

@register_image_processor_driver(ImageProcessorDriverType.NATIVE)
class NativeImageProcessorDriver(ImageProcessorDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    async def _run(self, action: ImageProcessorActionConfig, context: ComponentActionContext) -> Any:
        return await NativeImageProcessorAction(
            self.owner,
            action
        ).run(context)
