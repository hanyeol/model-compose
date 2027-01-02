from __future__ import annotations
from typing import TYPE_CHECKING

from typing import Optional, List, Dict, Any, Union, Tuple
from mindor.core.component.base import ComponentService
from mindor.dsl.schema.action import ImageSimilarityAnalyzerActionConfig
from mindor.core.foundation.cancellation import CancellationToken
from ..base import ImageSimilarityAnalyzerDriver, ImageSimilarityAnalyzerDriverType, register_image_similarity_analyzer_driver
from ..base import ComponentActionContext
from .common import ImageSimilarityAnalyzerAction
from PIL import Image as PILImage
import math

if TYPE_CHECKING:
    from PIL import Image as PILImage
    import numpy as np

class ImageSimilarityComparator:
    """Region-aware comparator scoring an image against a reference.

    Ported from paseriINU/reference-score (MIT). Kept as a plain class so the
    pure-numpy path can run inside a thread executor without asyncio bleeding
    into the math.
    """

    _AUTO_LONG_EDGE        = 800     # long-edge resolution for auto segmentation & measurement
    _AUTO_CELL_SIZE        = 12      # seed-cell side length in the shrunken reference
    _AUTO_PRE_SEG_SMOOTH   = 1.5     # Gaussian sigma applied before superpixel seeding
    _AUTO_MERGE_STRENGTH   = 2.4     # stop merging neighbor pairs once their cost exceeds this
    _AUTO_MIN_AREA_SHARE   = 0.0012  # regions below this fraction collapse into their neighbor
    _AUTO_THIN_WIDTH       = 5       # regions thinner than this dissolve into their neighbor
    _AUTO_NEAREST_REACH    = 4       # how many cells a current-image pixel may search for its seed
    _AUTO_COLOR_WEIGHT     = 0.4     # position weight translated into Lab units for nearest-seed ties
    _AUTO_COLOR_DRIFT      = 15      # cap on how far a region's color may shift between reference and image
    _AUTO_PLAIN_DELTA_E    = 4       # background is called plain when 90% of its Lab spread fits this ΔE
    _MEASURE_LONG_EDGE     = 1500    # long edge used to rescale blur radii across input sizes
    _MEASURE_FINE_SIGMA    = 1.2     # Gaussian sigma used before part/non-part color thresholding
    _MEASURE_WIDE_DEFAULT  = 6.0     # Gaussian sigma for the color-comparison smoothing pass
    _MEASURE_STEEPNESS     = 4       # score penalty multiplier per unit of ΔE
    _ALIGN_SCALE_STEP      = 1.0025  # finest multiplicative scale step searched
    _ALIGN_ROUNDS          = ((160, 8, 18, 0.25), (400, 2, 4, 0.02), (800, 1, 2, 0.006))
    _ALIGN_SHIFT_SHARE     = 0.004   # shift is flagged when its share of the long edge exceeds this
    _ALIGN_SCALE_LIMIT     = 0.01    # scale is flagged when |scale - 1| exceeds this
    _ALIGN_GAIN_LIMIT      = 0.05    # alignment is ignored unless it removes this share of the squared gap
    _HOTSPOT_BLUR_SHARE    = 0.004   # Gaussian sigma for hotspot detection, relative to the long edge
    _HOTSPOT_DELTA_E       = 10      # per-pixel ΔE threshold forming the hotspot mask
    _HOTSPOT_NAME_DELTA_E  = 18      # above this ΔE the hotspot is described as a color-name swap
    _DEPTH_FOREGROUND_FAR  = 0.15    # pixels closer than this share of the depth range count as foreground
    _DEPTH_FIT_ITERATIONS  = 12      # rounds of iteratively-reweighted least squares aligning the two depth scales
    _DEPTH_MIN_AREA_SHARE  = 0.001   # regions covering less than this share of the canvas are skipped
    _DEPTH_VALID_MIN_SHARE = 0.01    # at least this share of the canvas must agree on region + foreground to attempt a fit
    _CHART_MAX_WIDTH       = 1500    # chart output is downscaled to at most this width
    _CHART_FONT_SIZE       = 17      # on-chart label size in pixels
    _CHART_LABEL_MIN_GAP_X = 27      # minimum horizontal gap (in chart pixels) between two region-score labels
    _CHART_LABEL_MIN_GAP_Y = 19      # minimum vertical gap between two region-score labels
    _CHART_HOTSPOT_RAMP    = 40.0    # ΔE value that saturates the hotspot heatmap overlay
    _CHART_DEPTH_RAMP      = 25.0    # |depth_offset| (in percent) that saturates the depth heatmap overlay
    _CHART_COLOR_PASSED    = (63, 157, 74)    # green overlay for regions that reach the goal
    _CHART_COLOR_FAILED    = (220, 59, 52)    # red overlay — darkens with lower score
    _CHART_COLOR_IMAGE     = (36, 117, 216)   # blue overlay (image-side only on masks, depth back-sinker)
    _HUE_STEPS             = (
        ( 48, "red"    ),
        ( 85, "orange" ),
        (107, "yellow" ),
        (170, "green"  ),
        (225, "teal"   ),
        (312, "blue"   ),
        (345, "magenta"),
        (361, "red"    ),
    )

    def __init__(
        self,
        image: PILImage.Image,
        reference: PILImage.Image,
        image_depth: Optional[PILImage.Image] = None,
        reference_depth: Optional[PILImage.Image] = None,
    ):
        self.image = image
        self.reference = reference
        self.image_depth = image_depth
        self.reference_depth = reference_depth

    def compare(self, params: Dict[str, Any]) -> Dict[str, Any]:
        import numpy as np

        reference_rgb = self.reference.convert("RGB")
        width, height = reference_rgb.size

        alignment: Optional[Dict[str, Any]] = None
        aligned_source = self.image.convert("RGB")

        if params["align"]:
            alignment = self._align_to_reference(reference_rgb, aligned_source, width, height)
            aligned_source = self._warp_by_alignment(aligned_source, alignment, width, height)
        elif aligned_source.size != (width, height):
            aligned_source = aligned_source.resize((width, height), PILImage.LANCZOS)

        reference_array = np.asarray(reference_rgb, dtype=np.float64) / 255.0
        image_array     = np.asarray(aligned_source, dtype=np.float64) / 255.0

        reference_depth_array = self._depth_array_from_image(self.reference_depth, width, height)
        image_depth_array     = self._depth_array_from_image(self.image_depth, width, height)

        if params["regions"] is not None:
            regions, region_map, scale_factor, region_names_by_id, depth_delta_map = self._measure_manual_regions(
                reference_array,
                image_array,
                reference_depth_array,
                image_depth_array,
                params["regions"],
                params,
            )
        else:
            regions, region_map, scale_factor, region_names_by_id, depth_delta_map = self._measure_auto_regions(
                reference_array,
                image_array,
                reference_depth_array,
                image_depth_array,
                params,
            )

        overall_score = self._aggregate_overall_score(regions)

        hotspots: Optional[List[Dict[str, Any]]] = None
        hotspots_delta_e: Optional[np.ndarray] = None
        hotspot_scale: int = 1

        if params["return_hotspots"]:
            hotspots, hotspots_delta_e, hotspot_scale = self._find_hotspots(
                reference_array, image_array, region_map, region_names_by_id, scale_factor,
                max_count=params["max_hotspot_count"],
            )

        result: Dict[str, Any] = {
            "overall_score": overall_score,
            "goal_score":    params["goal_score"],
            "regions":       regions,
            "width":         width,
            "height":        height,
        }

        if hotspots is not None:
            result["hotspots"] = hotspots

        if alignment is not None:
            result["alignment"] = self._describe_alignment(alignment)

        if reference_depth_array is not None and image_depth_array is not None:
            result["depth_mean_abs_offset"] = self._aggregate_depth_offsets(regions)

        if params["return_chart"]:
            result["chart"] = self._draw_score_chart(reference_array, image_array, region_map, regions, scale_factor, params["goal_score"])

            if hotspots is not None:
                result["hotspot_chart"] = self._draw_hotspot_chart(reference_array, image_array, hotspots_delta_e, hotspots, hotspot_scale)

            if depth_delta_map is not None:
                result["depth_chart"] = self._draw_depth_chart(reference_array, image_array, depth_delta_map, regions)

        for region in regions:
            region.pop("_region_id", None)

        return result

    def _measure_auto_regions(
        self,
        reference_array: np.ndarray,
        image_array: np.ndarray,
        reference_depth_array: Optional[np.ndarray],
        image_depth_array: Optional[np.ndarray],
        params: Dict[str, Any],
    ) -> Tuple[List[Dict[str, Any]], Optional[np.ndarray], int, Dict[int, str], Optional[np.ndarray]]:
        import numpy as np

        shrunken_reference, scale_factor = self._shrink_to_long_edge(reference_array, self._AUTO_LONG_EDGE)
        shrunken_image, _ = self._shrink_to_long_edge(image_array, self._AUTO_LONG_EDGE)

        reference_lab = self._to_lab(self._gaussian_smooth(shrunken_reference, self._AUTO_PRE_SEG_SMOOTH))
        image_lab     = self._to_lab(self._gaussian_smooth(shrunken_image, self._AUTO_PRE_SEG_SMOOTH))

        seed_colors, seed_positions, seed_to_region = self._segment_reference(reference_lab)
        cell_grid = self._cell_assignments(reference_lab.shape[:2])

        reference_assignment = seed_to_region[
            self._nearest_seed(
                reference_lab, seed_colors, seed_positions, cell_grid,
                reach=self._AUTO_NEAREST_REACH, color_weight=self._AUTO_COLOR_WEIGHT,
            )
        ]
        region_count = int(reference_assignment.max()) + 1

        color_drift = np.zeros((region_count, 3))

        for region_id in range(region_count):
            belongs_to = reference_assignment == region_id
            if belongs_to.any():
                offset = np.median((image_lab - reference_lab)[belongs_to], axis=0)
                magnitude = np.linalg.norm(offset)
                color_drift[region_id] = offset * min(1.0, self._AUTO_COLOR_DRIFT / max(magnitude, 1e-9))

        image_assignment = seed_to_region[
            self._nearest_seed(
                image_lab, seed_colors + color_drift[seed_to_region], seed_positions, cell_grid,
                reach=self._AUTO_NEAREST_REACH, color_weight=self._AUTO_COLOR_WEIGHT,
            )
        ]

        wide_reference = self._to_lab(self._gaussian_smooth(
            shrunken_reference, self._MEASURE_WIDE_DEFAULT * max(reference_lab.shape[:2]) / self._MEASURE_LONG_EDGE,
        ))
        wide_image = self._to_lab(self._gaussian_smooth(
            shrunken_image, self._MEASURE_WIDE_DEFAULT * max(reference_lab.shape[:2]) / self._MEASURE_LONG_EDGE,
        ))

        regions: List[Dict[str, Any]] = []
        region_names_by_id: Dict[int, str] = {}
        used_names: Dict[str, int] = {}
        height_shrunk, width_shrunk = reference_lab.shape[:2]
        total_pixels = height_shrunk * width_shrunk
        min_region_area_shrunk = self._scale_min_area(params["min_region_area"], scale_factor)

        for region_id in range(region_count):
            reference_mask = reference_assignment == region_id

            if not reference_mask.any():
                continue

            ys, xs = np.nonzero(reference_mask)
            area_shrunk = int(reference_mask.sum())

            if min_region_area_shrunk is not None and area_shrunk < min_region_area_shrunk:
                continue

            name_base = self._region_name(ys, xs, height_shrunk, width_shrunk, reference_lab[reference_mask].mean(axis=0))
            used_names[name_base] = used_names.get(name_base, 0) + 1
            region_name = name_base if used_names[name_base] == 1 else f"{name_base}{used_names[name_base]}"

            image_mask = image_assignment == region_id
            overlap = reference_mask & image_mask
            either = reference_mask | image_mask

            shape_score = float(100.0 * overlap.sum() / either.sum())
            edge_offset = self._mask_edge_offset(reference_mask, image_mask, scale=scale_factor)

            sample_mask = overlap if overlap.sum() >= 0.2 * reference_mask.sum() else reference_mask
            delta = (wide_image - wide_reference)[sample_mask]
            color_score = float(max(100.0 - self._MEASURE_STEEPNESS * float(np.linalg.norm(delta, axis=1).mean()), 0.0))
            light_mean, red_mean, yellow_mean = (float(value) for value in delta.mean(axis=0))

            plain_lab = reference_lab[reference_mask]
            is_plain = (
                name_base.startswith("background")
                and bool((np.linalg.norm(plain_lab - np.median(plain_lab, axis=0), axis=1) > self._AUTO_PLAIN_DELTA_E).mean() < 0.1)
            )

            regions.append(self._build_region_record(
                name=region_name,
                polygon_mask=reference_mask,
                aligned_mask=image_mask,
                scale_factor=scale_factor,
                total_pixels=total_pixels,
                shape_score=shape_score,
                color_score=color_score,
                edge_offset=edge_offset,
                color_offset={"light": light_mean, "red": red_mean, "yellow": yellow_mean},
                anchor=(ys, xs),
                is_plain=is_plain,
                include_mask=params["return_mask"],
                goal_score=params["goal_score"],
            ))
            regions[-1]["_region_id"] = region_id
            region_names_by_id[region_id] = region_name

        regions.sort(key=lambda entry: entry["score"] if entry["score"] is not None else 0.0)

        if params["max_region_count"] is not None:
            regions = regions[:params["max_region_count"]]

        depth_delta_map: Optional[np.ndarray] = None
        if reference_depth_array is not None and image_depth_array is not None:
            depth_delta_map = self._attach_auto_depth_offsets(
                regions, reference_depth_array, image_depth_array,
                reference_assignment, image_assignment, scale_factor,
            )

        return regions, image_assignment, scale_factor, region_names_by_id, depth_delta_map

    def _measure_manual_regions(
        self,
        reference_array: np.ndarray,
        image_array: np.ndarray,
        reference_depth_array: Optional[np.ndarray],
        image_depth_array: Optional[np.ndarray],
        region_configs: List[Dict[str, Any]],
        params: Dict[str, Any],
    ) -> Tuple[List[Dict[str, Any]], Optional[np.ndarray], int, Dict[int, str], Optional[np.ndarray]]:
        import numpy as np

        if image_array.shape != reference_array.shape:
            raise ValueError("Manual-region scoring requires the current image to match the reference size.")

        height, width = reference_array.shape[:2]
        total_pixels = height * width
        long_edge = max(height, width)
        blur_scale = long_edge / self._MEASURE_LONG_EDGE

        regions: List[Dict[str, Any]] = []
        region_mask_pairs: List[Tuple[np.ndarray, np.ndarray]] = []

        for index, region_config in enumerate(region_configs):
            polygon = region_config["polygon"]
            name = region_config["name"] or f"region {index + 1}"
            fine_sigma = self._MEASURE_FINE_SIGMA * blur_scale
            wide_sigma = region_config["blur"] * blur_scale
            pad = math.ceil(3.0 * max(fine_sigma, wide_sigma)) + 2

            xs = [ vertex[0] for vertex in polygon ]
            ys = [ vertex[1] for vertex in polygon ]
            x0 = max(math.floor(min(xs)) - pad, 0)
            y0 = max(math.floor(min(ys)) - pad, 0)
            x1 = min(math.ceil(max(xs)) + pad, width)
            y1 = min(math.ceil(max(ys)) + pad, height)

            if x1 <= x0 or y1 <= y0:
                raise ValueError(f"Region '{name}' polygon lies outside the reference image bounds ({width}x{height}).")

            inside = self._polygon_mask(polygon, x0, y0, x1 - x0, y1 - y0)

            reference_crop = reference_array[y0:y1, x0:x1]
            image_crop     = image_array[y0:y1, x0:x1]

            has_part_colors = bool(region_config["part_colors"])

            if has_part_colors:
                reference_part = self._is_part_color(
                    self._to_lab(self._gaussian_smooth(reference_crop, fine_sigma)),
                    region_config["part_colors"], region_config["other_colors"],
                ) & inside
                image_part = self._is_part_color(
                    self._to_lab(self._gaussian_smooth(image_crop, fine_sigma)),
                    region_config["part_colors"], region_config["other_colors"],
                ) & inside
            else:
                reference_part = inside
                image_part = inside

            overlap = reference_part & image_part
            either = reference_part | image_part

            shape_score: Optional[float] = None
            edge_offset: Optional[Dict[str, Optional[float]]] = None

            if has_part_colors and reference_part.any():
                shape_score = float(100.0 * overlap.sum() / either.sum())
                edge_offset = self._mask_edge_offset(reference_part, image_part, scale=1)

            color_score: Optional[float] = None
            color_offset: Optional[Dict[str, float]] = None
            if overlap.any():
                delta = (
                    self._to_lab(self._gaussian_smooth(image_crop, wide_sigma))
                    - self._to_lab(self._gaussian_smooth(reference_crop, wide_sigma))
                )[overlap]
                color_score = float(max(100.0 - self._MEASURE_STEEPNESS * float(np.linalg.norm(delta, axis=1).mean()), 0.0))
                light_mean, red_mean, yellow_mean = (float(value) for value in delta.mean(axis=0))
                color_offset = {"light": light_mean, "red": red_mean, "yellow": yellow_mean}
            elif reference_part.any():
                color_score = 0.0

            global_mask = self._expand_mask_to_canvas(reference_part, x0, y0, width, height)
            global_aligned = self._expand_mask_to_canvas(image_part, x0, y0, width, height)
            anchor = self._mask_anchor(global_mask if global_mask.any() else self._expand_mask_to_canvas(inside, x0, y0, width, height))

            regions.append(self._build_region_record(
                name=name,
                polygon_mask=global_mask,
                aligned_mask=global_aligned,
                scale_factor=1,
                total_pixels=total_pixels,
                shape_score=shape_score,
                color_score=color_score,
                edge_offset=edge_offset,
                color_offset=color_offset,
                anchor=anchor,
                is_plain=False,
                include_mask=params["return_mask"],
                goal_score=params["goal_score"],
            ))
            region_mask_pairs.append((global_mask, global_aligned))

        depth_delta_map: Optional[np.ndarray] = None
        if reference_depth_array is not None and image_depth_array is not None:
            depth_delta_map = self._attach_manual_depth_offsets(regions, reference_depth_array, image_depth_array, region_mask_pairs)

        regions.sort(key=lambda entry: entry["score"] if entry["score"] is not None else 0.0)
        return regions, None, 1, {}, depth_delta_map

    def _aggregate_overall_score(self, regions: List[Dict[str, Any]]) -> Optional[float]:
        scored = [ region for region in regions if region["score"] is not None ]
        if not scored:
            return None

        weighted = [ region for region in scored if not region["is_plain_background"] ] or scored
        weights = [ math.sqrt(region["area_ratio"]) for region in weighted ]
        total_weight = sum(weights)

        if total_weight == 0:
            return None

        return float(sum(region["score"] * weight for region, weight in zip(weighted, weights)) / total_weight)

    def _build_region_record(
        self,
        name: str,
        polygon_mask: np.ndarray,
        aligned_mask: np.ndarray,
        scale_factor: int,
        total_pixels: int,
        shape_score: Optional[float],
        color_score: Optional[float],
        edge_offset: Optional[Dict[str, Optional[float]]],
        color_offset: Optional[Dict[str, float]],
        anchor: Tuple[np.ndarray, np.ndarray],
        is_plain: bool,
        include_mask: bool,
        goal_score: int,
    ) -> Dict[str, Any]:
        import numpy as np

        anchor_ys, anchor_xs = anchor
        area_shrunk = int(polygon_mask.sum())
        area = area_shrunk * (scale_factor ** 2)
        area_ratio = float(area_shrunk / total_pixels) if total_pixels else 0.0

        bounding_box = self._mask_bounding_box(polygon_mask, scale=scale_factor)
        point = self._anchor_point(anchor_ys, anchor_xs, scale=scale_factor)

        score_candidates = [ value for value in (shape_score, color_score) if value is not None ]
        score = min(score_candidates) if score_candidates else None

        record: Dict[str, Any] = {
            "name":                 name,
            "bounding_box":         bounding_box,
            "area":                 area,
            "area_ratio":           area_ratio,
            "shape_score":          shape_score,
            "color_score":          color_score,
            "score":                score,
            "point":                point,
            "is_plain_background":  is_plain,
            "passed":               score is not None and score >= goal_score,
            "advice":               self._build_advice(shape_score, color_score, edge_offset, color_offset),
        }

        if color_offset is not None:
            record["color_offset"] = color_offset

        if edge_offset is not None:
            record["edge_offset"] = edge_offset

        if include_mask:
            record["mask"] = self._mask_to_pil_image(polygon_mask, scale_factor)

            if aligned_mask is not None:
                record["aligned_mask"] = self._mask_to_pil_image(aligned_mask, scale_factor)

        return record

    def _build_advice(
        self,
        shape_score: Optional[float],
        color_score: Optional[float],
        edge_offset: Optional[Dict[str, Optional[float]]],
        color_offset: Optional[Dict[str, float]],
    ) -> List[str]:
        if shape_score is None and color_score is None:
            return [ "reference lacks the requested part colors" ]

        advice: List[str] = []

        if edge_offset is not None:
            for key, label, positive, negative in (
                ("left",   "left edge",   "right", "left"),
                ("right",  "right edge",  "right", "left"),
                ("top",    "top edge",    "down",  "up"),
                ("bottom", "bottom edge", "down",  "up"),
            ):
                value = edge_offset[key]
                if value is None or abs(value) < 2:
                    continue
                advice.append(f"{label} is {abs(value):.0f}px {positive if value > 0 else negative}")

        if color_offset is not None:
            for key, positive, negative in (
                ("light",  "too bright",     "too dark"),
                ("red",    "too red",        "not red enough"),
                ("yellow", "too yellow",     "not yellow enough"),
            ):
                value = color_offset[key]

                if abs(value) < 1.5:
                    continue

                advice.append(f"{positive if value > 0 else negative} ({value:+.1f})")

        return advice

    def _find_hotspots(
        self,
        reference_array: np.ndarray,
        image_array: np.ndarray,
        region_map: Optional[np.ndarray],
        region_names_by_id: Dict[int, str],
        scale_factor: int,
        max_count: int,
    ) -> Tuple[List[Dict[str, Any]], np.ndarray, int]:
        import numpy as np

        shrunken_reference, hotspot_scale = self._shrink_to_long_edge(reference_array, self._AUTO_LONG_EDGE)
        shrunken_image, _ = self._shrink_to_long_edge(image_array, self._AUTO_LONG_EDGE)

        height, width = shrunken_reference.shape[:2]
        raw_reference = self._to_lab(shrunken_reference)
        raw_image     = self._to_lab(shrunken_image)

        smooth_sigma = max(height, width) * self._HOTSPOT_BLUR_SHARE
        reference_lab = self._to_lab(self._gaussian_smooth(shrunken_reference, smooth_sigma))
        image_lab     = self._to_lab(self._gaussian_smooth(shrunken_image, smooth_sigma))

        delta_lab = image_lab - reference_lab
        delta_e = np.linalg.norm(delta_lab, axis=2)

        lumps, lump_count = self._connected_lumps(self._binary_open(delta_e > self._HOTSPOT_DELTA_E))
        total_by_lump = np.bincount(lumps.ravel(), delta_e.ravel(), lump_count + 1)
        total_by_lump[0] = 0.0

        hotspots: List[Dict[str, Any]] = []
        for rank_index, lump_id in enumerate(np.argsort(-total_by_lump, kind="stable")[:min(max_count, lump_count)]):
            lump_mask = lumps == lump_id
            ys, xs = np.nonzero(lump_mask)

            if ys.size == 0:
                continue

            reference_color = self._color_name(np.median(raw_reference[lump_mask], axis=0))
            image_color     = self._color_name(np.median(raw_image[lump_mask], axis=0))
            light_mean, red_mean, yellow_mean = (float(value) for value in delta_lab[lump_mask].mean(axis=0))
            delta_e_mean = float(delta_e[lump_mask].mean())

            near_region: Optional[str] = None

            if region_map is not None and region_names_by_id:
                ids, counts = np.unique(region_map[lump_mask], return_counts=True)
                near_region = region_names_by_id.get(int(ids[counts.argmax()]))

            x_min_original = int(xs.min() * hotspot_scale)
            y_min_original = int(ys.min() * hotspot_scale)
            x_max_original = int(min((xs.max() + 1) * hotspot_scale, reference_array.shape[1]))
            y_max_original = int(min((ys.max() + 1) * hotspot_scale, reference_array.shape[0]))

            hotspots.append({
                "rank":                 rank_index + 1,
                "bounding_box":         {
                    "x":      x_min_original,
                    "y":      y_min_original,
                    "width":  x_max_original - x_min_original,
                    "height": y_max_original - y_min_original,
                },
                "area_ratio":           float(lump_mask.mean()),
                "delta_e":              delta_e_mean,
                "reference_color_name": reference_color,
                "image_color_name":     image_color,
                "color_offset":         {"light": light_mean, "red": red_mean, "yellow": yellow_mean},
                "near_region":          near_region,
            })

        return hotspots, delta_e, hotspot_scale

    def _align_to_reference(
        self,
        reference: PILImage.Image,
        image: PILImage.Image,
        width: int,
        height: int,
    ) -> Dict[str, Any]:
        import numpy as np

        long_edge = max(reference.size)
        scale_exponent, offset_x, offset_y = 0, 0.0, 0.0

        def _as_lab(pic: PILImage.Image) -> np.ndarray:
            return self._to_lab(self._gaussian_smooth(np.asarray(pic, dtype=np.float64) / 255.0, 1.0))

        best: Optional[Tuple[float, int, float, float]] = None
        reference_round: Optional[np.ndarray] = None
        round_size: Optional[Tuple[int, int]] = None
        round_room = 2

        for round_long_edge, step, wide, far in self._ALIGN_ROUNDS:
            shrink = min(round_long_edge / long_edge, 1.0)
            round_size = tuple(max(round(dim * shrink), 8) for dim in reference.size)
            reference_round = _as_lab(reference.resize(round_size, PILImage.LANCZOS))
            round_room = max(round(max(round_size) * far), 2)
            best = None

            for exponent in range(scale_exponent - step * wide, scale_exponent + step * wide + 1, step):
                warped = self._warp_by_scale_and_shift(
                    image, round_size, self._ALIGN_SCALE_STEP ** exponent,
                    offset_x * shrink, offset_y * shrink, round_room,
                )
                squared_gap = self._shifted_squared_gap(reference_round, _as_lab(warped), round_room)
                i_offset, j_offset = np.unravel_index(squared_gap.argmin(), squared_gap.shape)

                candidate = (
                    float(squared_gap[i_offset, j_offset]),
                    exponent,
                    offset_x + (j_offset - round_room) / shrink * self._ALIGN_SCALE_STEP ** exponent,
                    offset_y + (i_offset - round_room) / shrink * self._ALIGN_SCALE_STEP ** exponent,
                )

                if best is None or candidate[0] < best[0] - 1e-9:
                    best = candidate

            _, scale_exponent, offset_x, offset_y = best

        zero_warp = self._warp_by_scale_and_shift(image, round_size, 1.0, 0.0, 0.0, 2)
        zero_gap = self._shifted_squared_gap(reference_round, _as_lab(zero_warp), 2)[2, 2]
        scale_ratio = self._ALIGN_SCALE_STEP ** scale_exponent
        gain = float(1.0 - best[0] / max(zero_gap, 1e-9)) if zero_gap > 1e-6 else 0.0

        return {
            "scale":     round(scale_ratio, 4),
            "offset_x":  round(float(offset_x), 1),
            "offset_y":  round(float(offset_y), 1),
            "gain":      round(gain, 3),
            "long_edge": long_edge,
        }

    def _warp_by_alignment(
        self,
        image: PILImage.Image,
        alignment: Dict[str, Any],
        width: int,
        height: int,
    ) -> PILImage.Image:
        return self._warp_by_scale_and_shift(image, (width, height), alignment["scale"], alignment["offset_x"], alignment["offset_y"], room=0)

    def _describe_alignment(self, alignment: Dict[str, Any]) -> Dict[str, Any]:
        gain_is_significant  = alignment["gain"] > self._ALIGN_GAIN_LIMIT
        shift_is_significant = max(abs(alignment["offset_x"]), abs(alignment["offset_y"])) > self._ALIGN_SHIFT_SHARE * alignment["long_edge"]
        scale_is_significant = abs(alignment["scale"] - 1.0) > self._ALIGN_SCALE_LIMIT

        return {
            "scale":     alignment["scale"],
            "offset_x":  alignment["offset_x"],
            "offset_y":  alignment["offset_y"],
            "gain":      alignment["gain"],
            "off_limit": gain_is_significant and (shift_is_significant or scale_is_significant),
        }

    def _draw_score_chart(
        self,
        reference_array: np.ndarray,
        image_array: np.ndarray,
        region_map: Optional[np.ndarray],
        regions: List[Dict[str, Any]],
        scale_factor: int,
        goal_score: int,
    ) -> PILImage.Image:
        import numpy as np
        from PIL import Image as PILImage, ImageDraw

        height, width = reference_array.shape[:2]
        overlay = self._fade_background(image_array, height, width)

        if region_map is not None:
            upsampled_map = region_map.repeat(scale_factor, axis=0).repeat(scale_factor, axis=1)[:height, :width]

            for region in regions:
                region_id = region.get("_region_id")

                if region_id is None:
                    continue

                inside_region = upsampled_map == region_id
                self._blend_region_overlay(overlay, inside_region, region["score"], goal_score)

            self._draw_region_boundaries(overlay, upsampled_map)
        else:
            for region, polygon_mask in zip(regions, self._region_polygons(regions, height, width)):
                self._blend_region_overlay(overlay, polygon_mask, region["score"], goal_score)

        chart, panel_stride, panel_scale = self._hstack_panels(reference_array, image_array, overlay)

        draw = ImageDraw.Draw(chart)
        font = self._chart_font()
        placed: List[Tuple[float, float]] = []

        for region in sorted(regions, key=lambda entry: entry["score"] if entry["score"] is not None else 0.0):
            if region["score"] is None:
                continue

            anchor_x = (region["point"]["x"] + panel_stride * 2) * panel_scale
            anchor_y = region["point"]["y"] * panel_scale

            if any(abs(anchor_x - prev_x) <= self._CHART_LABEL_MIN_GAP_X and abs(anchor_y - prev_y) <= self._CHART_LABEL_MIN_GAP_Y for prev_x, prev_y in placed):
                continue

            placed.append((anchor_x, anchor_y))
            draw.text(
                (anchor_x, anchor_y),
                f"{region['score']:.0f}",
                font=font, fill="white", stroke_width=3, stroke_fill=(20, 20, 20), anchor="mm",
            )

        return chart

    def _draw_hotspot_chart(
        self,
        reference_array: np.ndarray,
        image_array: np.ndarray,
        delta_e: np.ndarray,
        hotspots: List[Dict[str, Any]],
        hotspot_scale: int,
    ) -> PILImage.Image:
        import numpy as np
        from PIL import Image as PILImage, ImageDraw

        height, width = reference_array.shape[:2]
        overlay = self._fade_background(image_array, height, width)

        heat = np.clip(delta_e / self._CHART_HOTSPOT_RAMP, 0.0, 1.0) ** 0.7
        heat = heat.repeat(hotspot_scale, axis=0).repeat(hotspot_scale, axis=1)[:height, :width, None]
        overlay[:] = overlay * (1.0 - heat) + np.array(self._CHART_COLOR_FAILED) * heat

        chart, panel_stride, panel_scale = self._hstack_panels(reference_array, image_array, overlay)

        draw = ImageDraw.Draw(chart)
        font = self._chart_font()

        for hotspot in reversed(hotspots):
            box = hotspot["bounding_box"]
            for panel_index in range(3):
                panel_offset = panel_index * panel_stride
                draw.rectangle([
                    (box["x"] + panel_offset) * panel_scale,
                    box["y"] * panel_scale,
                    (box["x"] + box["width"] + panel_offset) * panel_scale,
                    (box["y"] + box["height"]) * panel_scale,
                ], outline=self._CHART_COLOR_IMAGE, width=2)

            rank_x = (box["x"] + panel_stride * 2) * panel_scale + 3
            rank_y = max(box["y"] * panel_scale - 9, 9)
            draw.text(
                (rank_x, rank_y),
                str(hotspot["rank"]),
                font=font, fill="white", stroke_width=3, stroke_fill=self._CHART_COLOR_IMAGE, anchor="lm",
            )

        return chart

    def _draw_depth_chart(
        self,
        reference_array: np.ndarray,
        image_array: np.ndarray,
        depth_delta_map: np.ndarray,
        regions: List[Dict[str, Any]],
    ) -> PILImage.Image:
        import numpy as np
        from PIL import Image as PILImage, ImageDraw

        height, width = reference_array.shape[:2]
        overlay = self._fade_background(image_array, height, width)

        heat = (np.clip(np.abs(depth_delta_map) / self._CHART_DEPTH_RAMP, 0.0, 1.0) ** 0.7)[..., None]
        tinted = np.where(
            depth_delta_map[..., None] > 0,
            np.array(self._CHART_COLOR_FAILED),
            np.array(self._CHART_COLOR_IMAGE),
        )
        overlay[:] = overlay * (1.0 - heat) + tinted * heat

        chart, panel_stride, panel_scale = self._hstack_panels(reference_array, image_array, overlay)

        draw = ImageDraw.Draw(chart)
        font = self._chart_font()

        for region in regions:
            offset = region.get("depth_offset")
            if offset is None or region.get("bounding_box") is None:
                continue

            box = region["bounding_box"]
            label_x = (box["x"] + box["width"] / 2 + panel_stride * 2) * panel_scale
            label_y = (box["y"] + box["height"] / 2) * panel_scale
            draw.text(
                (label_x, label_y),
                f"{offset:+.0f}%",
                font=font, fill="white", stroke_width=3, stroke_fill=(20, 20, 20), anchor="mm",
            )

        return chart

    def _fade_background(self, image_array: np.ndarray, height: int, width: int) -> np.ndarray:
        import numpy as np

        luma = image_array.mean(axis=2, keepdims=True).repeat(3, axis=2)
        return (luma * 110.0 + 135.0)[:height, :width]

    def _blend_region_overlay(
        self,
        overlay: np.ndarray,
        inside_region: np.ndarray,
        score: Optional[float],
        goal_score: int,
    ) -> None:
        import numpy as np

        if not inside_region.any():
            return

        if score is None:
            tint = self._CHART_COLOR_FAILED
            strength = 0.12
        elif round(score) >= goal_score:
            tint = self._CHART_COLOR_PASSED
            strength = 0.35
        else:
            tint = self._CHART_COLOR_FAILED
            strength = 0.12 + 0.78 * ((goal_score - score) / goal_score) ** 0.6

        overlay[inside_region] = overlay[inside_region] * (1.0 - strength) + np.array(tint) * strength

    def _draw_region_boundaries(self, overlay: np.ndarray, region_map: np.ndarray) -> None:
        import numpy as np

        boundary = np.zeros(region_map.shape, dtype=bool)
        boundary[:, 1:] |= region_map[:, 1:] != region_map[:, :-1]
        boundary[1:]    |= region_map[1:]    != region_map[:-1]
        overlay[boundary] = 255.0

    def _region_polygons(
        self,
        regions: List[Dict[str, Any]],
        height: int,
        width: int,
    ) -> List[np.ndarray]:
        import numpy as np

        polygons: List[np.ndarray] = []

        for region in regions:
            box = region.get("bounding_box")
            if box is None:
                polygons.append(np.zeros((height, width), dtype=bool))
                continue

            mask = np.zeros((height, width), dtype=bool)
            x_end = min(box["x"] + box["width"], width)
            y_end = min(box["y"] + box["height"], height)
            mask[max(box["y"], 0):y_end, max(box["x"], 0):x_end] = True
            polygons.append(mask)

        return polygons

    def _hstack_panels(
        self,
        reference_array: np.ndarray,
        image_array: np.ndarray,
        overlay: np.ndarray,
    ) -> Tuple[PILImage.Image, int, float]:
        import numpy as np
        from PIL import Image as PILImage

        height, width = overlay.shape[:2]
        separator_width = max(width // 80, 4)
        separator = np.full((height, separator_width, 3), 230, dtype=np.uint8)

        reference_u8 = (reference_array * 255.0).round().astype(np.uint8)
        image_u8     = (image_array * 255.0).round().astype(np.uint8)
        overlay_u8   = overlay.clip(0, 255).astype(np.uint8)

        stacked = np.hstack([reference_u8, separator, image_u8, separator, overlay_u8])
        chart = PILImage.fromarray(stacked)
        panel_scale = min(self._CHART_MAX_WIDTH / chart.width, 3.0)
        target_size = (round(chart.width * panel_scale), round(chart.height * panel_scale))

        return chart.resize(target_size, PILImage.LANCZOS), width + separator_width, panel_scale

    def _chart_font(self):
        from PIL import ImageFont
        return ImageFont.load_default(self._CHART_FONT_SIZE)

    def _warp_by_scale_and_shift(
        self,
        image: PILImage.Image,
        target_size: Tuple[int, int],
        scale: float,
        offset_x: float,
        offset_y: float,
        room: int,
    ) -> PILImage.Image:
        import numpy as np

        target_width, target_height = target_size
        source_per_ref = min(image.width / target_width, image.height / target_height) * scale

        box_x = [ image.width  / 2 + (sign * (target_width  / 2 + room) + offset_x / scale) * source_per_ref for sign in (-1, 1) ]
        box_y = [ image.height / 2 + (sign * (target_height / 2 + room) + offset_y / scale) * source_per_ref for sign in (-1, 1) ]
        pad = max(int(math.ceil(max(-box_x[0], box_x[1] - image.width, -box_y[0], box_y[1] - image.height, 0))) + 1, 1)

        padded = PILImage.fromarray(np.pad(np.asarray(image), [(pad, pad), (pad, pad), (0, 0)], mode="edge"))
        crop_box = (box_x[0] + pad, box_y[0] + pad, box_x[1] + pad, box_y[1] + pad)

        return padded.resize((target_width + 2 * room, target_height + 2 * room), PILImage.LANCZOS, box=crop_box)

    def _shifted_squared_gap(self, reference: np.ndarray, image: np.ndarray, room: int) -> np.ndarray:
        import numpy as np

        height, width = reference.shape[:2]
        big_height, big_width = image.shape[:2]
        out = np.zeros((2 * room + 1, 2 * room + 1))
        padded_ones = np.conj(np.fft.rfft2(np.ones((height, width)), (big_height, big_width)))

        for channel in range(3):
            def _cut(freq):
                return np.fft.irfft2(freq, (big_height, big_width))[:2 * room + 1, :2 * room + 1]

            out += (
                (reference[..., channel] ** 2).sum()
                - 2.0 * _cut(np.fft.rfft2(image[..., channel]) * np.conj(np.fft.rfft2(reference[..., channel], (big_height, big_width))))
                + _cut(np.fft.rfft2(image[..., channel] ** 2) * padded_ones)
            )

        return out / (height * width)

    def _shrink_to_long_edge(self, array: np.ndarray, long_edge: int) -> Tuple[np.ndarray, int]:
        import numpy as np

        factor = max(1, math.ceil(max(array.shape[:2]) / long_edge))
        shrunken_height = math.ceil(array.shape[0] / factor)
        shrunken_width  = math.ceil(array.shape[1] / factor)

        padded = np.pad(
            array,
            [(0, shrunken_height * factor - array.shape[0]), (0, shrunken_width * factor - array.shape[1]), (0, 0)],
            mode="edge",
        )
        shrunken = padded.reshape(shrunken_height, factor, shrunken_width, factor, 3).mean(axis=(1, 3))

        return shrunken, factor

    def _scale_min_area(self, min_area: Optional[int], scale_factor: int) -> Optional[int]:
        if min_area is None:
            return None
        return max(1, min_area // (scale_factor ** 2))

    def _depth_array_from_image(
        self,
        depth: Optional[PILImage.Image],
        width: int,
        height: int,
    ) -> Optional[np.ndarray]:
        import numpy as np
        from PIL import Image as PILImage

        if depth is None:
            return None

        if depth.size != (width, height):
            depth = depth.resize((width, height), PILImage.BILINEAR)

        return np.asarray(depth.convert("L"), dtype=np.float64)

    def _attach_auto_depth_offsets(
        self,
        regions: List[Dict[str, Any]],
        reference_depth: np.ndarray,
        image_depth: np.ndarray,
        reference_assignment: np.ndarray,
        image_assignment: np.ndarray,
        scale_factor: int,
    ) -> Optional[np.ndarray]:
        import numpy as np

        height, width = reference_depth.shape
        reference_map = reference_assignment.repeat(scale_factor, axis=0).repeat(scale_factor, axis=1)[:height, :width]
        image_map     = image_assignment.repeat(scale_factor, axis=0).repeat(scale_factor, axis=1)[:height, :width]

        plain_region_ids = [ region["_region_id"] for region in regions if region["is_plain_background"] ]
        in_foreground = self._is_near_foreground(reference_depth) & self._is_near_foreground(image_depth)
        valid = in_foreground & (reference_map == image_map) & ~np.isin(reference_map, plain_region_ids)

        total_pixels = height * width

        if valid.sum() < total_pixels * self._DEPTH_VALID_MIN_SHARE:
            return None

        fit = self._fit_depth_maps(reference_depth[valid], image_depth[valid])
        delta_map = self._depth_delta_map(reference_depth, image_depth, valid, fit)

        for region in regions:
            region_valid = valid & (reference_map == region["_region_id"])

            if region_valid.sum() < total_pixels * self._DEPTH_MIN_AREA_SHARE:
                continue

            region["depth_offset"] = round(float(delta_map[region_valid].mean()), 1)

        return delta_map

    def _attach_manual_depth_offsets(
        self,
        regions: List[Dict[str, Any]],
        reference_depth: np.ndarray,
        image_depth: np.ndarray,
        region_mask_pairs: List[Tuple[np.ndarray, np.ndarray]],
    ) -> Optional[np.ndarray]:
        import numpy as np

        height, width = reference_depth.shape
        in_foreground = self._is_near_foreground(reference_depth) & self._is_near_foreground(image_depth)
        per_region_valid = [
            in_foreground & reference_mask & image_mask
            for reference_mask, image_mask in region_mask_pairs
        ]
        valid = np.zeros_like(in_foreground)

        for region_valid in per_region_valid:
            valid |= region_valid

        total_pixels = height * width

        if valid.sum() < total_pixels * self._DEPTH_VALID_MIN_SHARE:
            return None

        fit = self._fit_depth_maps(reference_depth[valid], image_depth[valid])
        delta_map = self._depth_delta_map(reference_depth, image_depth, valid, fit)

        for region, region_valid in zip(regions, per_region_valid):
            if region_valid.sum() < total_pixels * self._DEPTH_MIN_AREA_SHARE:
                continue

            region["depth_offset"] = round(float(delta_map[region_valid].mean()), 1)

        return delta_map

    def _depth_delta_map(
        self,
        reference_depth: np.ndarray,
        image_depth: np.ndarray,
        valid: np.ndarray,
        fit: Tuple[float, float, float, float],
    ) -> np.ndarray:
        import numpy as np

        scale, image_center, reference_center, span = fit
        predicted_reference = scale * (image_depth[valid] - image_center) + reference_center

        delta_map = np.zeros_like(reference_depth)
        delta_map[valid] = (predicted_reference - reference_depth[valid]) / max(span, 1e-9) * 100.0

        return delta_map

    def _fit_depth_maps(
        self,
        reference_values: np.ndarray,
        image_values: np.ndarray,
    ) -> Tuple[float, float, float, float]:
        import numpy as np

        weights = np.ones(len(image_values))
        scale: float = 1.0
        image_center: float = 0.0
        reference_center: float = 0.0

        for _ in range(self._DEPTH_FIT_ITERATIONS):
            image_center     = float(np.average(image_values, weights=weights))
            reference_center = float(np.average(reference_values, weights=weights))
            covariance = float(np.average((image_values - image_center) * (reference_values - reference_center), weights=weights))
            variance   = float(max(np.average((image_values - image_center) ** 2, weights=weights), 1e-12))
            scale = covariance / variance
            residual = np.abs(scale * (image_values - image_center) + reference_center - reference_values)
            weights  = 1.0 / np.maximum(residual / max(1.5 * float(np.median(residual)), 1e-9), 1.0)

        low, high = np.percentile(reference_values, (2, 98))
        span = float(high - low)

        return scale, image_center, reference_center, span

    def _is_near_foreground(self, depth: np.ndarray) -> np.ndarray:
        import numpy as np

        low, high = np.percentile(depth, (1, 99))
        return (depth - low) / max(float(high - low), 1e-9) > self._DEPTH_FOREGROUND_FAR

    def _aggregate_depth_offsets(self, regions: List[Dict[str, Any]]) -> Optional[float]:
        offsets = [ abs(region["depth_offset"]) for region in regions if "depth_offset" in region ]

        if not offsets:
            return None

        return round(sum(offsets) / len(offsets), 2)

    def _segment_reference(self, lab: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        import numpy as np
        import heapq

        height, width = lab.shape[:2]
        cell_grid = self._cell_assignments((height, width))
        grid_height, grid_width = self._grid_dimensions(height, width)
        seed_count = grid_height * grid_width

        ys, xs = np.mgrid[:height, :width]
        assignment = cell_grid[0] * grid_width + cell_grid[1]
        seed_colors = np.zeros((seed_count, 3))
        seed_positions = np.zeros((seed_count, 2))

        for iteration in range(7):
            pixel_counts = np.bincount(assignment.ravel(), minlength=seed_count).astype(np.float64)
            alive = pixel_counts > 0

            for channel in range(3):
                seed_colors[alive, channel] = np.bincount(assignment.ravel(), lab[..., channel].ravel(), seed_count)[alive] / pixel_counts[alive]

            for axis_index, coord in enumerate((ys, xs)):
                seed_positions[alive, axis_index] = np.bincount(assignment.ravel(), coord.ravel(), seed_count)[alive] / pixel_counts[alive]

            if iteration < 6:
                assignment = self._nearest_seed(lab, seed_colors, seed_positions, cell_grid, reach=1, color_weight=1.0)

        adjacency: List[Dict[int, int]] = [ {} for _ in range(seed_count) ]
        for left, right in ((assignment[:, :-1], assignment[:, 1:]), (assignment[:-1], assignment[1:])):
            touching = left != right
            pairs, counts = np.unique(np.stack([ left[touching], right[touching] ], axis=1), axis=0, return_counts=True)
            for (seed_a, seed_b), count in zip(pairs, counts):
                seed_a, seed_b, count = int(seed_a), int(seed_b), int(count)
                adjacency[seed_a][seed_b] = adjacency[seed_a].get(seed_b, 0) + count
                adjacency[seed_b][seed_a] = adjacency[seed_b].get(seed_a, 0) + count

        region_size  = pixel_counts.copy()
        region_color = seed_colors.copy()
        root_of      = list(range(seed_count))
        merge_age    = [0] * seed_count
        total_pixels = height * width

        def _color_gap(a: int, b: int) -> float:
            return float(math.sqrt(float(((region_color[a] - region_color[b]) ** 2).sum())))

        def _merge_cost(a: int, b: int) -> float:
            size_weight = (region_size[a] * region_size[b] / (region_size[a] + region_size[b]) / total_pixels) ** 0.25
            return _color_gap(a, b) * float(size_weight)

        heap: List[Tuple[float, int, int, int, int]] = [
            (_merge_cost(seed_a, seed_b), seed_a, seed_b, 0, 0)
            for seed_a in range(seed_count)
            for seed_b in adjacency[seed_a]
            if seed_a < seed_b
        ]
        heapq.heapify(heap)

        def _join(keep: int, fold: int) -> None:
            region_color[keep] = (region_color[keep] * region_size[keep] + region_color[fold] * region_size[fold]) / (region_size[keep] + region_size[fold])
            region_size[keep] += region_size[fold]
            region_size[fold]  = 0.0
            root_of[fold] = keep
            merge_age[keep] += 1
            merge_age[fold] += 1

            for neighbor, edge_length in adjacency[fold].items():
                adjacency[neighbor].pop(fold, None)
                if neighbor == keep:
                    continue
                adjacency[neighbor][keep] = adjacency[keep].get(neighbor, 0) + edge_length
                adjacency[keep][neighbor] = adjacency[neighbor][keep]
            adjacency[fold] = {}

        while heap:
            cost, seed_a, seed_b, age_a, age_b = heapq.heappop(heap)

            if cost > self._AUTO_MERGE_STRENGTH:
                break

            if merge_age[seed_a] != age_a or merge_age[seed_b] != age_b:
                continue

            if root_of[seed_a] != seed_a or root_of[seed_b] != seed_b:
                continue

            _join(seed_a, seed_b)

            for neighbor in sorted(adjacency[seed_a]):
                low, high = min(seed_a, neighbor), max(seed_a, neighbor)
                heapq.heappush(heap, (_merge_cost(low, high), low, high, merge_age[low], merge_age[high]))

        def _is_thin(seed: int) -> bool:
            return 2.0 * region_size[seed] / sum(adjacency[seed].values()) < self._AUTO_THIN_WIDTH

        while True:
            undersized = [
                seed for seed in range(seed_count)
                if root_of[seed] == seed
                and region_size[seed] > 0
                and adjacency[seed]
                and (region_size[seed] < self._AUTO_MIN_AREA_SHARE * total_pixels or _is_thin(seed))
            ]
            if not undersized:
                break

            seed = min(undersized, key=lambda candidate: (region_size[candidate], candidate))
            neighbor = min(adjacency[seed], key=lambda candidate: (_color_gap(seed, candidate), candidate))
            _join(min(seed, neighbor), max(seed, neighbor))

        def _root(seed: int) -> int:
            while root_of[seed] != seed:
                seed = root_of[seed]
            return seed

        roots = [ _root(seed) for seed in range(seed_count) ]
        order = sorted({ root for root in roots if region_size[root] > 0 }, key=lambda root: (-region_size[root], root))
        seed_to_region = np.array([
            order.index(root) if root in order else 0
            for root in roots
        ])

        return seed_colors, seed_positions, seed_to_region

    def _nearest_seed(
        self,
        lab: np.ndarray,
        seed_colors: np.ndarray,
        seed_positions: np.ndarray,
        cell_grid: Tuple[np.ndarray, np.ndarray],
        reach: int,
        color_weight: float,
    ) -> np.ndarray:
        import numpy as np

        height, width = lab.shape[:2]
        grid_height, grid_width = self._grid_dimensions(height, width)
        ys, xs = np.mgrid[:height, :width]
        best_distance = np.full((height, width), np.inf)
        winner = np.zeros((height, width), dtype=int)
        cell_y, cell_x = cell_grid

        for delta_y in range(-reach, reach + 1):
            for delta_x in range(-reach, reach + 1):
                neighbor_y = cell_y + delta_y
                neighbor_x = cell_x + delta_x
                in_bounds = (neighbor_y >= 0) & (neighbor_y < grid_height) & (neighbor_x >= 0) & (neighbor_x < grid_width)
                seed_index = np.clip(neighbor_y, 0, grid_height - 1) * grid_width + np.clip(neighbor_x, 0, grid_width - 1)

                color_distance = ((lab - seed_colors[seed_index]) ** 2).sum(axis=-1)
                position_distance = (color_weight ** 2) * ((ys - seed_positions[seed_index, 0]) ** 2 + (xs - seed_positions[seed_index, 1]) ** 2)
                distance = color_distance + position_distance
                distance[~in_bounds] = np.inf

                closer = distance < best_distance
                best_distance[closer] = distance[closer]
                winner[closer] = seed_index[closer]

        return winner

    def _cell_assignments(self, shape: Tuple[int, int]) -> Tuple[np.ndarray, np.ndarray]:
        import numpy as np

        height, width = shape
        grid_height, grid_width = self._grid_dimensions(height, width)
        ys, xs = np.mgrid[:height, :width]

        return ys * grid_height // height, xs * grid_width // width

    def _grid_dimensions(self, height: int, width: int) -> Tuple[int, int]:
        return max(1, math.floor(height / self._AUTO_CELL_SIZE + 0.5)), max(1, math.floor(width / self._AUTO_CELL_SIZE + 0.5))

    def _gaussian_smooth(self, array: np.ndarray, sigma: float) -> np.ndarray:
        import numpy as np

        kernel = self._gaussian_ramp(sigma)
        radius = len(kernel) // 2

        for axis in (0, 1):
            padding = [ (radius, radius) if axis_index == axis else (0, 0) for axis_index in range(array.ndim) ]
            padded = np.pad(array, padding, mode="reflect")
            length = array.shape[axis]
            array = sum(weight * np.take(padded, range(offset, offset + length), axis=axis) for offset, weight in enumerate(kernel))

        return array

    def _gaussian_ramp(self, sigma: float) -> np.ndarray:
        import numpy as np

        radius = max(math.ceil(3.0 * sigma), 1)
        indices = np.arange(-radius, radius + 1)
        weights = np.exp(-0.5 * (indices / sigma) ** 2)

        return weights / weights.sum()

    def _to_lab(self, array: np.ndarray) -> np.ndarray:
        import numpy as np

        array = np.asarray(array, dtype=np.float64)
        linear = np.where(array > 0.04045, ((array + 0.055) / 1.055) ** 2.4, array / 12.92)
        matrix = np.array([
            [0.412453, 0.212671, 0.019334],
            [0.357580, 0.715160, 0.119193],
            [0.180423, 0.072169, 0.950227],
        ])
        white_point = np.array([0.950456, 1.0, 1.088754])
        xyz = linear @ matrix / white_point
        f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16.0 / 116.0)

        return np.stack([
            116.0 * f[..., 1] - 16.0,
            500.0 * (f[..., 0] - f[..., 1]),
            200.0 * (f[..., 1] - f[..., 2]),
        ], axis=-1)

    def _hex_colors_to_lab(self, hex_colors: List[str]) -> np.ndarray:
        import numpy as np

        return self._to_lab(np.array([
            [ int(code[index:index + 2], 16) / 255.0 for index in (1, 3, 5) ]
            for code in hex_colors
        ]))

    def _is_part_color(self, lab: np.ndarray, part_colors: List[str], other_colors: List[str]) -> np.ndarray:
        import numpy as np

        def _nearest(palette: List[str]) -> np.ndarray:
            palette_lab = self._hex_colors_to_lab(palette)
            return np.min([ ((lab - sample) ** 2).sum(axis=-1) for sample in palette_lab ], axis=0)

        return _nearest(part_colors) < _nearest(other_colors)

    def _polygon_mask(
        self,
        polygon: List[Tuple[float, float]],
        x0: int,
        y0: int,
        width: int,
        height: int,
    ) -> np.ndarray:
        import numpy as np

        xs = np.arange(x0, x0 + width)[None] + 0.5
        ys = np.arange(y0, y0 + height)[:, None] + 0.5
        inside = np.zeros((height, width), dtype=bool)

        for (ax, ay), (bx, by) in zip(polygon, polygon[1:] + polygon[:1]):
            if ay == by:
                continue
            crossed = ((ay > ys) != (by > ys)) & (xs < (bx - ax) * (ys - ay) / (by - ay) + ax)
            inside ^= crossed

        return inside

    def _expand_mask_to_canvas(
        self,
        mask: np.ndarray,
        x0: int,
        y0: int,
        width: int,
        height: int,
    ) -> np.ndarray:
        import numpy as np

        canvas = np.zeros((height, width), dtype=bool)
        canvas[y0:y0 + mask.shape[0], x0:x0 + mask.shape[1]] = mask

        return canvas

    def _mask_edge_offset(
        self,
        reference_mask: np.ndarray,
        image_mask: np.ndarray,
        scale: int,
    ) -> Dict[str, Optional[float]]:
        import numpy as np

        offsets: Dict[str, Optional[float]] = {}

        for axis, first_key, last_key in ((1, "left", "right"), (0, "top", "bottom")):
            length = reference_mask.shape[axis]
            shared = reference_mask.any(axis=axis) & image_mask.any(axis=axis)

            def _first(mask):
                return mask.argmax(axis=axis)

            def _last(mask):
                return length - 1 - np.flip(mask, axis=axis).argmax(axis=axis)

            for key, locator in ((first_key, _first), (last_key, _last)):
                offsets[key] = float(np.median((locator(image_mask) - locator(reference_mask))[shared]) * scale) if shared.any() else None

        return offsets

    def _mask_bounding_box(self, mask: np.ndarray, scale: int) -> Optional[Dict[str, int]]:
        import numpy as np

        if not mask.any():
            return None

        ys, xs = np.nonzero(mask)
        y_min, y_max = int(ys.min()), int(ys.max())
        x_min, x_max = int(xs.min()), int(xs.max())

        return {
            "x":      x_min * scale,
            "y":      y_min * scale,
            "width":  (x_max - x_min + 1) * scale,
            "height": (y_max - y_min + 1) * scale,
        }

    def _mask_anchor(self, mask: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        import numpy as np

        return np.nonzero(mask)

    def _anchor_point(self, ys: np.ndarray, xs: np.ndarray, scale: int) -> Optional[Dict[str, int]]:
        import numpy as np

        if ys.size == 0:
            return None

        center_y = ys.mean()
        center_x = xs.mean()
        pick = int(np.argmin((ys - center_y) ** 2 + (xs - center_x) ** 2))

        return {
            "x": int(xs[pick] * scale + scale // 2),
            "y": int(ys[pick] * scale + scale // 2),
        }

    def _mask_to_pil_image(self, mask: np.ndarray, scale: int) -> PILImage.Image:
        import numpy as np

        if scale > 1:
            mask = mask.repeat(scale, axis=0).repeat(scale, axis=1)

        return PILImage.fromarray(mask.astype(np.uint8) * 255, mode="L")

    def _binary_open(self, mask: np.ndarray) -> np.ndarray:
        import numpy as np

        def _pad(plane: np.ndarray, fill: bool) -> np.ndarray:
            return np.pad(plane, 1, constant_values=fill)

        def _neighbors(plane: np.ndarray) -> List[np.ndarray]:
            return [
                plane[1 + dy:plane.shape[0] - 1 + dy, 1 + dx:plane.shape[1] - 1 + dx]
                for dy in (-1, 0, 1)
                for dx in (-1, 0, 1)
            ]

        eroded  = np.all(_neighbors(_pad(mask, True)), axis=0)
        dilated = np.any(_neighbors(_pad(eroded, False)), axis=0)

        return dilated

    def _connected_lumps(self, mask: np.ndarray) -> Tuple[np.ndarray, int]:
        import numpy as np

        height, width = mask.shape
        edge = np.diff(np.pad(mask.astype("i1"), [(0, 0), (1, 1)]), axis=1)
        row_ys, row_starts = np.nonzero(edge == 1)
        row_ends = np.nonzero(edge == -1)[1]
        root = list(range(len(row_ys)))

        def _find(run_index: int) -> int:
            while root[run_index] != run_index:
                root[run_index] = root[root[run_index]]
                run_index = root[run_index]
            return run_index

        first_in_row = np.searchsorted(row_ys, np.arange(height + 1))

        for y in range(1, height):
            prev_cursor, current_cursor = first_in_row[y - 1], first_in_row[y]
            while prev_cursor < first_in_row[y] and current_cursor < first_in_row[y + 1]:
                if row_starts[prev_cursor] <= row_ends[current_cursor] and row_starts[current_cursor] <= row_ends[prev_cursor]:
                    top = _find(prev_cursor)
                    bottom = _find(current_cursor)
                    root[max(top, bottom)] = min(top, bottom)
                if row_ends[prev_cursor] < row_ends[current_cursor]:
                    prev_cursor += 1
                else:
                    current_cursor += 1

        labels: Dict[int, int] = {}
        out = np.zeros((height, width), dtype=int)

        for run_index, (y, start, end) in enumerate(zip(row_ys, row_starts, row_ends)):
            out[y, start:end] = labels.setdefault(_find(run_index), len(labels) + 1)

        return out, len(labels)

    def _color_name(self, lab: np.ndarray) -> str:
        luminance, a_channel, b_channel = float(lab[0]), float(lab[1]), float(lab[2])
        chroma = math.hypot(a_channel, b_channel)
        hue = math.degrees(math.atan2(b_channel, a_channel)) % 360

        if chroma < 7:
            if luminance > 88:
                return "white"
            if luminance > 65:
                return "light gray"
            if luminance > 35:
                return "gray"
            return "black"

        if luminance < 18:
            return "black"

        if 40 <= hue < 107 and chroma < 14 and luminance > 88:
            return "cream"

        if 20 <= hue < 95 and chroma < 45:
            if luminance > 60:
                return "skin" if chroma < 30 else "pale orange"
            if luminance > 32:
                return "brown"
            return "dark brown"

        for boundary, name in self._HUE_STEPS:
            if hue < boundary:
                return name

        return "red"

    def _region_name(
        self,
        ys: np.ndarray,
        xs: np.ndarray,
        height: int,
        width: int,
        lab_mean: np.ndarray,
    ) -> str:
        if ys.min() == 0 and xs.min() == 0 and xs.max() == width - 1:
            return f"background {self._color_name(lab_mean)}"

        center_y_ratio = ys.mean() / height
        center_x_ratio = xs.mean() / width
        vertical = "top" if center_y_ratio < 1 / 3 else "bottom" if center_y_ratio >= 2 / 3 else "middle"
        horizontal = "left" if center_x_ratio < 1 / 3 else "right" if center_x_ratio >= 2 / 3 else "center"

        return f"{vertical}-{horizontal} {self._color_name(lab_mean)}"

class NativeImageSimilarityAnalyzerAction(ImageSimilarityAnalyzerAction):
    async def _analyze(
        self,
        image: PILImage.Image,
        reference: PILImage.Image,
        image_depth: Optional[PILImage.Image],
        reference_depth: Optional[PILImage.Image],
        params: Dict[str, Any],
        cancellation_token: Optional[CancellationToken] = None,
    ) -> Dict[str, Any]:
        def _compare() -> Dict[str, Any]:
            return ImageSimilarityComparator(image, reference, image_depth, reference_depth).compare(params)

        return await self._run_in_executor(_compare)

@register_image_similarity_analyzer_driver(ImageSimilarityAnalyzerDriverType.NATIVE)
class NativeImageSimilarityAnalyzerDriver(ImageSimilarityAnalyzerDriver):
    def __init__(self, owner: ComponentService, daemon: bool):
        super().__init__(owner, daemon)

    def _get_setup_requirements(self) -> Optional[List[Union[str, Tuple[str, List[str]]]]]:
        return [ "numpy", "pillow" ]

    async def _run(self, action: ImageSimilarityAnalyzerActionConfig, context: ComponentActionContext) -> Any:
        return await NativeImageSimilarityAnalyzerAction(
            self.owner,
            action
        ).run(context)
