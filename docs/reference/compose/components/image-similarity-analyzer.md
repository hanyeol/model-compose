# Image Similarity Analyzer Component

The image similarity analyzer component compares a current image against a reference image and returns a **structured per-region report** — shape (intersection-over-union of detected parts), color (CIE ΔE over the overlap), combined region score, per-region advice describing where the part drifted, and optionally the largest per-pixel color-difference hotspots. Supplying depth maps for both images extends the report with a third axis: how much each region sits forward or back relative to the reference, detected via a robust linear fit that removes the per-model scale difference. Use it to evaluate image-generation / 3D-render / retouch output against a target, not just as a scalar similarity but as a spatial breakdown an AI loop can act on.

## Basic Configuration

```yaml
component:
  type: image-similarity-analyzer
  driver: native
  action:
    image: ${input.image}
    reference: ${input.reference}
    goal_score: 90
```

## Configuration Options

### Component Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Must be `image-similarity-analyzer` |
| `driver` | string | `native` | Similarity backend. Only `native` (numpy + Pillow) is shipped |
| `actions` | array | `[]` | List of comparison actions |

### Action Configuration

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `image` | any | **required** | Current image whose similarity to the reference is measured |
| `reference` | any | **required** | Reference image the current image is scored against |
| `image_depth` | any | `null` | Depth map (L-mode) of the current image; must be paired with `reference_depth` |
| `reference_depth` | any | `null` | Depth map (L-mode) of the reference image; must be paired with `image_depth` |
| `regions` | array | `null` | Manual regions of interest; omit to auto-segment the reference |
| `align` | boolean | `false` | Whether to globally align the image to the reference before scoring |
| `goal_score` | integer | `90` | Region score at which a region is flagged as `passed` (0-100) |
| `min_region_area` | integer | `null` | Drop auto-regions smaller than this area in reference-image pixels |
| `max_region_count` | integer | `null` | Keep only the largest auto-regions up to this count |
| `return_mask` | boolean | `false` | Whether to include per-region masks in the output |
| `return_hotspots` | boolean | `false` | Whether to include the region-independent color-difference ranking |
| `max_hotspot_count` | integer | `10` | Maximum number of hotspots returned when `return_hotspots` is true |
| `return_chart` | boolean | `false` | Whether to attach score / hotspot / depth chart images for visual inspection |
| `output` | string | `null` | Output template applied to the collected result |

Passing both `image_depth` and `reference_depth` automatically enables depth comparison; neither means depth is skipped. Providing only one raises `ValueError`.

### Region Fields (`regions[]`)

Each item in `regions` defines one manually-drawn region of interest. When `regions` is provided, the **auto segmentation is skipped** — only the given regions are scored, and the current image must already match the reference size.

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `name` | string | `null` | Human-readable label for this region; derived from position and color when omitted |
| `polygon` | list of `[x, y]` | **required** | Closed polygon vertices (≥3) in reference-image pixel coordinates |
| `part_colors` | list of hex | `[]` | Hex colors sampled inside the part (`#rrggbb`); empty to score the whole polygon area |
| `other_colors` | list of hex | `[]` | Hex colors sampled outside the part (background, neighbors); required when `part_colors` is present |
| `blur` | float | `6.0` | Gaussian blur radius in pixels applied before color comparison |

## Supported Drivers

### Native

Numpy-only port of [paseriINU/reference-score](https://github.com/paseriINU/reference-score) (MIT). All math runs in a thread executor to avoid blocking the event loop.

```yaml
component:
  type: image-similarity-analyzer
  driver: native
```

**Auto-installed dependencies:** `numpy`, `pillow`

## Score Definitions

- **Shape score** = intersection-over-union between the reference part and the detected image part, scaled to 0-100.
- **Color score** = `100 − 4 × mean_ΔE` over the overlap, clipped at 0. Uses CIE Lab (D65).
- **Region score** = `min(shape, color)`. A region is `passed: true` once its score reaches `goal_score`.
- **Overall score** = `Σ(score × √area_ratio) / Σ(√area_ratio)` across regions, excluding flat backgrounds when they aren't the only scorable regions. The square-root weighting prevents corner-edge slivers and faces from being treated equally by area.

90 is a working threshold chosen by the upstream project, not an absolute calibration; tune `goal_score` to your content and re-interpret `passed` accordingly.

## Output Format

### Common Fields

Every successful comparison returns:

```python
{
  "overall_score":          77.4,   # area-weighted mean of region scores (None if no scorable regions)
  "goal_score":             90,     # echoed from the action config
  "regions":               [ ... ], # see below
  "width":                  1280,
  "height":                 720,
  "depth_mean_abs_offset":  5.2,    # only when depth maps were provided; mean |offset| across regions
  "chart":          PIL.Image,      # only when return_chart=true; score map overlay
  "hotspot_chart":  PIL.Image,      # only when return_chart + return_hotspots
  "depth_chart":    PIL.Image,      # only when return_chart + depth maps provided
}
```

### Region Output (`regions[]`)

```python
{
  "name":                 "bottom-center brown",
  "bounding_box":         {"x": 294, "y": 1222, "width": 108, "height": 60},
  "area":                 12345,              # pixels in reference coords
  "area_ratio":           0.022,              # fraction of the (shrunken) analysis canvas
  "shape_score":          41.0,               # None when the region has no part-color discrimination
  "color_score":          67.0,               # None when there is no overlap or no reference pixels
  "score":                41.0,               # min of the above; None if both are None
  "point":                {"x": 350, "y": 1252}, # label anchor, nearest pixel to the region centroid
  "is_plain_background":  false,              # true when the region is flat enough to be treated as background
  "passed":               false,              # score is not None and score >= goal_score
  "advice":              ["right edge is 3px right", "too bright (+2.1)"],
  "color_offset":         {"light": 2.1, "red": -0.3, "yellow":  1.4},  # mean Lab delta on the overlap
  "edge_offset":          {"left": -1.0, "right": 3.0, "top": 0.0, "bottom": 2.0},  # pixel shift per edge
  "depth_offset":         -7.8,             # only when depth maps were provided; % of reference depth range
  # "mask":         PIL.Image (L-mode),     # only when return_mask=true
  # "aligned_mask": PIL.Image (L-mode),     # only when return_mask=true and an image-side mask exists
}
```

`color_offset` entries are Lab-space deltas: `light` is L, `red` is a, `yellow` is b. `edge_offset` signs follow image-pixel coordinates — positive `x` is right, positive `y` is down. `depth_offset` signs follow the reference's depth scale after alignment — positive means the current image has that region sitting **forward** of the reference, negative means **behind**.

### Hotspot Output (`hotspots[]`, when `return_hotspots: true`)

Region-independent color-difference clusters, sorted by cumulative ΔE. Use them when drift crosses region boundaries or when parts are missing/added.

```python
{
  "rank":                 1,
  "bounding_box":         {"x": 298, "y": 1188, "width": 102, "height": 36},
  "area_ratio":           0.012,
  "delta_e":              12.4,               # mean ΔE inside the hotspot mask
  "reference_color_name": "green",
  "image_color_name":     "cream",
  "color_offset":         {"light": 3.1, "red": -0.8, "yellow": 5.2},
  "near_region":          "bottom-center green",  # nearest auto-region name, or null in manual mode
}
```

### Alignment Output (`alignment`, when `align: true`)

```python
{
  "scale":     1.0205,           # detected isotropic scale (image → reference)
  "offset_x":  -21.0,            # detected shift in reference pixels; positive is right
  "offset_y":  -11.0,
  "gain":      0.998,            # fraction of the squared-gap the alignment removes
  "off_limit": true,             # true when gain, shift, and scale together exceed the significant-drift thresholds
}
```

`off_limit` is meant as a "this drift is worth warning about" gate, not as a correctness signal.

## Chart Output (`return_chart: true`)

Turning on `return_chart` attaches one to three PIL `RGB` images to the result, each a 3-panel composite (reference | current | overlay) sized to at most 1500 pixels wide:

- `chart` — region score map. Passed regions tint green, failed regions tint red (darker = lower score); each region's score is drawn as a number on top.
- `hotspot_chart` — only when `return_hotspots: true`. Per-pixel ΔE heatmap with numbered hotspot boxes.
- `depth_chart` — only when `image_depth` + `reference_depth` were provided. Per-pixel depth delta heatmap: red = forward of reference, blue = behind; each qualifying region gets its `depth_offset` percentage drawn on top.

Use the charts as-is for visual diffing or pass them into a VLM prompt alongside the structured metrics.

## Depth Comparison

Supplying both `image_depth` and `reference_depth` adds a third axis to the analysis. Monocular depth models produce **relative** depth (per-image normalized), not metric depth, so raw subtraction between two depth maps is meaningless — the two maps live on different scales. Instead the component:

1. Masks to pixels both maps agree are near-foreground (above the bottom 15 % of each map's 1st–99th percentile range).
2. Restricts the valid set to pixels where both sides agree on region membership (auto mode) or inside the same polygon part (manual mode).
3. Excludes regions flagged as `is_plain_background`.
4. Fits `reference ≈ scale · image + offset` via 12 rounds of iteratively-reweighted least squares so strongly-deviating regions don't drag the fit.
5. Normalizes per-pixel residuals by the 2nd–98th percentile span of the reference depth, reporting them as a percentage per region.

Regions covering less than 0.1 % of the canvas are skipped and carry no `depth_offset`. When the comparable-pixel share falls below 1 % of the canvas, depth comparison is skipped entirely and no region receives a `depth_offset`.

In refscore's validation this threshold settled around 4 % noise under lighting / compression / hair-color changes. The upstream author treats 8 % as the warning line; tune it to your content.

## Auto Segmentation vs Manual Regions

The component takes two different paths depending on whether `regions` is provided:

| | Auto (`regions` omitted) | Manual (`regions` given) |
|---|---|---|
| Segmentation | Superpixel + cost-based merging on the reference | None; each polygon is its own region |
| Image size | Current image is resized to the reference size | Current image must already match the reference |
| Shape score | IoU between reference region and current-image region | IoU between part-color and non-part-color masks inside the polygon (only when `part_colors` is set) |
| Region names | Position + color (e.g. `middle-center yellow`) | From `name`, or `region N` if omitted |
| Hotspot `near_region` | Set to the nearest auto-region name | Always `null` |

When mixing the two, run two separate actions. Automatic regions collapse similar-colored neighbors (e.g. skin + ears under the same color fold together); pass `regions` for those cases.

## Multiple Actions Configuration

```yaml
component:
  type: image-similarity-analyzer
  driver: native
  actions:
    - id: quick-compare
      image: ${input.image}
      reference: ${input.reference}

    - id: full-report
      image: ${input.image}
      reference: ${input.reference}
      align: true
      return_hotspots: true
      max_hotspot_count: 5
```

## Integration with Workflows

### Gate an Image-Generation Step on a Reference

```yaml
workflows:
  - id: generate-then-score
    jobs:
      - id: render
        component: generator
        input: ${input}

      - id: score
        component: comparator
        input:
          image: ${render.image}
          reference: ${input.reference}
          goal_score: 85

components:
  - id: comparator
    type: image-similarity-analyzer
    action:
      image: ${input.image}
      reference: ${input.reference}
      goal_score: ${input.goal_score | 90}
```

Downstream jobs can branch on `score.overall_score >= score.goal_score` to decide whether to accept or retry.

### Detect Drift Hotspots for an AI Retouch Loop

```yaml
components:
  - id: comparator
    type: image-similarity-analyzer
    action:
      image: ${input.image}
      reference: ${input.reference}
      return_hotspots: true
      max_hotspot_count: 3
```

Feed `hotspots[*]` (each entry carries a bounding box, ΔE magnitude, and color-name swap) into a prompt telling the AI where to repaint.

### Add Depth to the Comparison

Chain two `depth-estimation` jobs into the analyzer via `image_depth` / `reference_depth`:

```yaml
workflows:
  - id: compare-with-depth
    jobs:
      - id: reference-depth
        component: depth
        input:
          image: ${input.reference as image}

      - id: image-depth
        component: depth
        input:
          image: ${input.image as image}

      - id: score
        component: comparator
        input:
          image: ${input.image as image}
          reference: ${input.reference as image}
          image_depth: ${image-depth.depth}
          reference_depth: ${reference-depth.depth}

components:
  - id: comparator
    type: image-similarity-analyzer
    action:
      image: ${input.image as image}
      reference: ${input.reference as image}
      image_depth: ${input.image_depth as image}
      reference_depth: ${input.reference_depth as image}

  - id: depth
    type: model
    task: depth-estimation
    model: depth-anything/Depth-Anything-V2-Small-hf
```

The analyzer delegates depth estimation to the existing `depth-estimation` component — it never loads a depth model itself. Each region that clears the size and foreground gates gets a `depth_offset` in percent of the reference depth range.

### Separate Auto and Manual Passes on the Same Pair

Auto regions give a broad overview; manual regions pin specific parts (hair strands, eyes, small logos) that the automatic pass would fold into their neighbors.

```yaml
components:
  - id: comparator
    type: image-similarity-analyzer
    actions:
      - id: overview
        image: ${input.image}
        reference: ${input.reference}

      - id: focused
        image: ${input.image}
        reference: ${input.reference}
        regions:
          - name: left pupil
            polygon: [[420, 260], [500, 260], [500, 330], [420, 330]]
            part_colors: ["#1b1b1b"]
            other_colors: ["#d9b89a"]
            blur: 2.5
```

## Best Practices

1. **Validate `reference` against itself first** — `action: { image: ref, reference: ref }` should return `overall_score: 100`. Anything lower means the images differ on disk (EXIF orientation, ICC profile, silent resize in transit).
2. **Camera drift lowers shape scores before colors** — turn `align: true` on when comparing outputs from renders whose camera or canvas may have shifted. The gain detector refuses spurious alignments (`off_limit: false` when the fit doesn't remove enough squared-gap).
3. **`regions` requires matching canvas sizes** — reference-coordinate polygons are meaningless if the current image has a different size. Pre-resize with `image-processor` or drop into auto mode.
4. **`part_colors` needs a clear contrast to work** — sampling both a "part" color and an "other" color is how IoU is computed inside the polygon. A region with only `part_colors` but no `other_colors` is rejected at config time.
5. **`blur` scales with image size** — the default `6.0` is tuned for ~1500px long-edge content. For small thumbnails use `2-3`; for 4K renders bump to `10-12`.
6. **`goal_score` is a working threshold, not a guarantee** — the upstream project picked 90 for AI-steering prompts. Calibrate against your own labeled set; some content can legitimately cap out below 80 (fur, text glyphs).
7. **The `score` field is `min(shape, color)` on purpose** — a region that has the right color but the wrong outline (e.g. a band that slid sideways) should fail. Averaging would hide the structural defect.
8. **`overall_score` drops plain backgrounds when possible** — the square-root area weighting combined with the `is_plain_background` exclusion stops "most of the canvas is grey wall" from inflating the score. On purely flat content this fallback is bypassed so the score still reports something.
9. **`hotspots` does not score, it ranks** — the list is sorted by cumulative ΔE and is meant for "where do I look first", not "how bad is it". Use `regions[*].score` for gating.
10. **Single-pair per action** — the action takes one `image` + one `reference` per call. Batch images by looping at the workflow level, not inside the action, so each pair's failure is isolated.
11. **No learning, no GPU, no model download** — the native driver is pure numpy + Pillow. Startup is instant and fully deterministic given the same inputs and constants.
12. **Depth comparison needs both maps** — supplying only one side raises `ValueError`. Chain the analyzer after two `depth-estimation` jobs (one on the reference, one on the image) rather than running depth inside the analyzer, so the depth model loads once per run and is fully observable in the workflow graph.
13. **Depth `offset` magnitudes are percentages, not pixels** — they scale with the reference depth range (2nd–98th percentile) so they stay comparable across different canvases and depth models. Treat ±8 % as the same kind of working threshold that `goal_score: 90` is for color/shape.
14. **Chart output is optional and opt-in** — `return_chart: true` adds `chart` (always), `hotspot_chart` (when `return_hotspots`), and `depth_chart` (when depth maps provided). Charts are PIL `RGB` images sized to at most 1500 px wide; serialize via `as image;base64` / `as image;data-uri` or pass directly into a follow-up VLM job.

## Credits

The scoring math (superpixel segmentation, CIE ΔE color scoring, FFT-based global alignment, hotspot clustering) is ported from [paseriINU/reference-score](https://github.com/paseriINU/reference-score) (MIT). The component wraps that logic in a model-compose action and adapts its output to the project's region conventions (`bounding_box`, `score`, `mask`).
