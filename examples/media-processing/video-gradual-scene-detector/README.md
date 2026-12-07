# Video Gradual Scene Detector Example

This example demonstrates how to use model-compose with the `video-gradual-scene-detector` component to catch scene boundaries that hard-cut detectors miss — fades, dissolves, wipes, and slides.

## Overview

Hard-cut detectors (e.g., PySceneDetect) see a boundary as "one frame is already the next shot" — large frame-to-frame difference. Gradual transitions change the picture slowly over many frames, so each step is small and hard-cut detectors do not fire. This example provides 2 workflows:

1. **Gradual Only**: Scan the video for gradual transitions and return them
2. **Hard Cuts + Gradual**: Combine PySceneDetect (hard cuts) with the gradual scanner so the output covers both kinds of boundary without double-reporting

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- FFmpeg installed (required for `video-frame-extractor`)
- Python dependencies are automatically installed on first run:
  - `numpy`, `opencv-python` for the gradual scanner
  - `scenedetect[opencv]` for the `cut-detector` workflow

### Setup

Navigate to this example directory:
```bash
cd examples/media-processing/video-gradual-scene-detector
```

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

   The service will start:
   - API endpoint: http://localhost:8080/api
   - Web UI: http://localhost:8081

2. **Run workflows:**

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Select a workflow from the dropdown
   - Upload a video file
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   # Gradual transitions only
   model-compose run detect-gradual --input '{"video": "/path/to/video.mp4"}'

   # Hard cuts + gradual transitions combined
   model-compose run detect-all-boundaries --input '{"video": "/path/to/video.mp4"}'
   ```

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "workflow=detect-gradual" \
     -F "video=@/path/to/video.mp4"
   ```

## Component Details

### Video Gradual Scene Detector Component

- **Type**: `video-gradual-scene-detector`
- **Purpose**: Scan a decoded frame sequence for fades / dissolves / wipes / slides
- **Drivers**:
  - `opencv` - Farneback optical-flow gated scanner (the only driver today)

### Pairing with `video-scene-detector`

- `video-scene-detector` finds hard cuts from the video file directly
- `video-gradual-scene-detector` takes decoded frames (from `video-frame-extractor`) plus an optional `known_boundaries` list — windows around those boundaries are skipped so the same boundary is not re-reported

## Workflow Details

### 1. Detect Gradual Transitions

**ID**: `detect-gradual`
**Description**: Scan the video for gradual transitions only.

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `video` | file | Yes | - | Video file to analyze |

### 2. Detect Hard Cuts + Gradual Transitions

**ID**: `detect-all-boundaries`
**Description**: Find both hard cuts and gradual transitions in one video. Output includes both lists.

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `video` | file | Yes | - | Video file to analyze |

### Output Format

Each gradual transition record:

| Field | Type | Description |
|-------|------|-------------|
| `start_frame` | integer | Last frame still showing the old shot |
| `end_frame` | integer | First frame fully showing the new shot |
| `boundary_frame` | integer | Frame where the new shot takes over (progress crosses 0.5) |
| `frame_rate` | number | Source frame rate used for window-length conversion |

#### Example Output (`detect-gradual`)

```json
{
  "gradual": [
    {
      "start_frame":    412,
      "end_frame":      428,
      "boundary_frame": 420,
      "frame_rate":      30.0
    }
  ]
}
```

#### Example Output (`detect-all-boundaries`)

```json
{
  "hard_cuts": [
    { "index": 0, "start_frame": 0,   "end_frame": 370, ... },
    { "index": 1, "start_frame": 370, "end_frame": 860, ... }
  ],
  "gradual": [
    { "start_frame": 412, "end_frame": 428, "boundary_frame": 420, "frame_rate": 30.0 }
  ]
}
```

## Customization

### Tuning the Scanner

Open `model-compose.yml` and add any of the `opencv` driver fields under the gradual detector action:

```yaml
- id: gradual-detector
  type: video-gradual-scene-detector
  driver: opencv
  action:
    frames: ${input.frames}
    frame_rate: 30
    window_lengths: ["200ms", "350ms", "600ms", "1s", "1.5s"]
    plateau_share: 0.3
    motion_warp_threshold: 0.45
    endpoint_min_std: 12.0
```

| Field | Default | What it does |
|-------|---------|-------------|
| `window_lengths` | `["200ms", "350ms", "600ms", "1s", "1.5s"]` | Candidate transition durations the scanner tries at each position |
| `plateau_share` | `0.3` | How steady the "before" and "after" must be relative to the change across the window |
| `motion_warp_threshold` | `0.45` | Stricter (lower) rejects pans/zooms more aggressively; too strict starts dropping real transitions |
| `endpoint_min_std` | `12.0` | Rejects fades-on-plain-ground (title cards over black) — lower this only if you want those |

### Frame Rate Matters

Set the extractor's `frame_rate` to the source's native rate. Downsampling (e.g., `frame_rate: 10` on a 30 fps source) collapses short transitions (fast wipes, flashes) into a handful of frames and the plateau/ramp/plateau structure stops reading.

### This Detector Does Not Classify

It finds boundaries but does not label them as fade / dissolve / wipe / slide. Chain `video-scene-transition-classifier` after it to assign a kind to each boundary.
