# Image Similarity Analyzer Example

This example demonstrates how to use model-compose with the `image-similarity-analyzer` component to score a current image against a reference image, per region, for both **shape** (IoU between detected parts) and **color** (CIE ΔE between corresponding pixels).

## Overview

Unlike scalar similarity (LPIPS, SSIM, CLIP-image-sim), this component returns a **structured per-region report**: an overall score plus, for each region, its bounding box, shape/color sub-scores, a combined min score, optional advice describing where the part drifted, and (optionally) the per-pixel color-difference hotspots. Paired depth maps extend the report with per-region depth offsets, and a `return_chart` flag attaches PIL overlay images for visual inspection. The intended use is to let an AI loop (image generation, 3D rendering, manual retouching) see *which* part of its output drifted from a target, not just *how much*.

This example provides 6 workflows:

1. **Compare Images (Auto Regions)**: Segment the reference into color-clustered regions automatically, then score each region in the current image.
2. **Compare + Hotspots**: Same as above, plus a ranked list of the largest per-pixel color-difference clusters — useful when drift crosses region boundaries or when a part is missing/added.
3. **Compare After Global Alignment**: Detect a global scale/shift between the two images and warp the current image to match before scoring. Camera or canvas drift otherwise drives shape scores down even when the parts themselves are correct.
4. **Compare a Manually Drawn Region**: Score only within a user-defined polygon, optionally narrowing to a "part" color to separate e.g. hair strands from the surrounding skin.
5. **Compare + Per-Region Depth Offsets**: Chain two `depth-estimation` jobs (one on each image) into the analyzer. Each auto-region gets a `depth_offset` percent showing how much it sits forward (positive) or back (negative) of the reference depth after scale alignment — catches flat-looking 3D renders that pass the 2D shape/color gate.
6. **Compare + Chart Overlays**: Run the full stack and attach three PIL chart images — score map (green = passed, red = failed), hotspot heatmap, depth heatmap (red = forward, blue = back). Useful for attaching visual evidence to an AI prompt or reviewing drift at a glance.

## How Scores Are Defined

- **Shape score** = intersection-over-union between the reference part and the detected image part, scaled to 0-100.
- **Color score** = 100 - 4 × mean ΔE over the overlapping pixels, clipped at 0.
- **Region score** = `min(shape, color)`. A region passes when its score reaches `goal_score` (default 90).
- **Overall score** = area-weighted (square-root of pixel share) mean of all region scores, ignoring flat backgrounds when possible so they don't inflate the number.

90 is a working threshold, not an absolute. Change `goal_score` to fit your content and re-interpret "passed" accordingly.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH

The analyzer's native driver uses only `numpy` and `Pillow` — no external models or services. The two depth-aware workflows (`compare-with-depth` and `compare-to-charts`) also pull in `depth-anything/Depth-Anything-V2-Small-hf` (~100 MB) for depth estimation on the first run.

### Setup

Navigate to this example directory:
```bash
cd examples/media-processing/image-similarity-analyzer
```

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

   The service will start:
   - API endpoint: http://localhost:8080/api
   - Web UI: http://localhost:8081

2. **Call the API (auto-compare):**
   ```bash
   curl -X POST http://localhost:8080/api/runs \
     -H "Content-Type: application/json" \
     -d '{
       "workflow_id": "auto-compare",
       "input": {
         "image": "https://example.com/current.png",
         "reference": "https://example.com/reference.png",
         "goal_score": 90
       }
     }'
   ```

## Output Shape

A single call returns:
```json
{
  "overall_score": 77.4,
  "goal_score": 90,
  "width": 1280,
  "height": 720,
  "regions": [
    {
      "name": "bottom-center brown",
      "bounding_box": {"x": 294, "y": 1222, "width": 108, "height": 60},
      "area": 12345,
      "area_ratio": 0.022,
      "shape_score": 41.0,
      "color_score": 67.0,
      "score": 41.0,
      "point": {"x": 350, "y": 1252},
      "advice": ["right edge is 3px right", "too bright (+2.1)"],
      "color_offset": {"light": 2.1, "red": -0.3, "yellow": 1.4},
      "edge_offset":  {"left": -1.0, "right": 3.0, "top": 0.0, "bottom": 2.0},
      "is_plain_background": false,
      "passed": false
    }
  ]
}
```

With `return_hotspots: true`, each result also carries a `hotspots` array ranked by cumulative ΔE. With `align: true`, a short `alignment` block reports the detected scale/shift and whether it exceeded the "significant drift" threshold (`off_limit`). With `return_mask: true`, each region carries a PIL L-mode mask covering the reference part (and the detected image part when available).

When both `image_depth` and `reference_depth` are supplied, each qualifying region picks up a `depth_offset` (percent of reference depth range; positive = forward, negative = back) and the top-level report adds a `depth_mean_abs_offset`. The `compare-with-depth` workflow chains two `depth-estimation` jobs into the analyzer so you only pass the RGB pair:

```bash
curl -X POST http://localhost:8080/api/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "compare-with-depth",
    "input": {
      "image": "https://example.com/current.png",
      "reference": "https://example.com/reference.png"
    }
  }'
```

With `return_chart: true` (enabled by the `compare-to-charts` workflow), the result also carries PIL `RGB` chart images sized at most 1500 px wide:

- `chart` — reference | current | per-region score overlay with scores drawn on top.
- `hotspot_chart` — only when `return_hotspots` is also on; ΔE heatmap with numbered rank boxes.
- `depth_chart` — only when depth maps were provided; per-pixel depth delta heatmap with region `±N%` labels.

Serialize them with `as image;base64` / `as image;data-uri` in a follow-up job, or feed them straight into a VLM prompt for "please retouch the red area" instructions.

## Notes

- When `regions` is given, **the two images must already be the same size**. Reference-coordinate polygons are meaningless if the current image has a different canvas.
- Automatic regions are derived from color-clustered superpixels of the **reference**; the current image's pixels are then attached to whichever reference region they best match in color + position. Large-scale camera shifts therefore lower shape scores even when parts are visually correct — turn `align: true` on or accept that camera drift is being measured alongside part drift.
- Shape scores are undefined when `part_colors` is empty in a manual region; in that case only `color_score` is reported and region score equals color score.

## Credits

The scoring algorithm is a port of [paseriINU/reference-score](https://github.com/paseriINU/reference-score) (MIT), kept faithful to the original math so scores produced here can be compared with the reference project's outputs.
