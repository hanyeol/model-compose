# Pose Detection Model Task Example

This example demonstrates how to detect human body keypoints with an Ultralytics YOLO pose model via model-compose's built-in `pose-detection` task, providing fast multi-person pose analysis with the ubiquitous COCO 17-point convention.

## Overview

This workflow provides local pose detection that:

1. **Local Pose Model**: Runs an Ultralytics YOLO pose checkpoint locally without external APIs
2. **COCO 17-point Keypoints**: Returns nose, eyes, ears, shoulders, elbows, wrists, hips, knees, and ankles per person
3. **Multi-Person Detection**: Optimized for detecting many people in the same frame
4. **Bounding Box & Score**: Returns the model's own bounding box and detection score per pose
5. **Optional Skeleton Image**: Can render a per-pose skeleton image (natural layout or OpenPose BODY_18, ControlNet-ready)
6. **Automatic Model Management**: Downloads the `yolo11n-pose.pt` checkpoint on first use and caches it under `~/.cache/mindor/models/ultralytics/`

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources to run Ultralytics / PyTorch (recommended: 4GB+ RAM)
- Python environment with `ultralytics`, `torch`, and `Pillow` (installed automatically on first run)

### Model Setup

The `yolo11n-pose.pt` checkpoint is downloaded automatically on first run from the Ultralytics v8.3.0 release assets and cached under `~/.cache/mindor/models/ultralytics/`. No manual setup is required.

To use a different checkpoint, change `model.path` / `model.url` to point at another YOLO pose weights file (see "Choosing a different checkpoint" below).

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   # Basic multi-person pose detection
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "max_detection_count": 5}'

   # Render an OpenPose-style skeleton image
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "return_skeleton_image": true, "skeleton_format": "openpose"}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image file
   - Optionally adjust `max_detection_count`, `min_confidence`, and toggle `return_skeleton_image` with `skeleton_format`
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "max_detection_count": 5}'
   ```

## Component Details

### Pose Detection Model Component
- **Type**: Model component with `pose-detection` task
- **Family**: `yolo`
- **Model**: `yolo11n-pose.pt` (auto-downloaded on first run)
- **Features**:
  - Multi-person detection optimized for dense scenes
  - 17 COCO keypoints per pose
  - Model-provided bounding box and detection score
  - Optional skeleton image rendering (natural 17-point layout or OpenPose BODY_18)
  - Serial execution (`max_concurrent_count: 1`) to bound GPU memory

### Model Information: YOLO11-Pose (Ultralytics)
- **Developer**: Ultralytics
- **Type**: Single-stage multi-person pose detection
- **Keypoints**: 17 COCO (nose, eyes, ears, shoulders, elbows, wrists, hips, knees, ankles)
- **No 3D or segmentation**: YOLO pose emits 2D keypoints and bounding boxes only
- **License**: AGPL-3.0 (commercial license available from Ultralytics)

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `image` | image | Yes | - | Input image file (JPEG, PNG, etc.) |
| `max_detection_count` | int | No | 5 | Maximum number of poses detected per image |
| `min_confidence` | float | No | 0.5 | Minimum pose detection confidence (0.0 - 1.0) |
| `return_skeleton_image` | bool | No | false | Render a per-pose skeleton image on a black canvas |
| `skeleton_format` | string | No | `natural` | Skeleton layout: `natural` (17-point) or `openpose` (BODY_18, ControlNet-ready) |

Note: `return_keypoints_3d` and `return_segmentation_mask` are not supported by the YOLO family.

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `result.poses` | array | Detected poses. Each pose includes `bounding_box`, `score`, and (by default) `keypoints`; may also include `skeleton_image` when requested |
| `result.width` | int | Width of the analyzed image in pixels |
| `result.height` | int | Height of the analyzed image in pixels |

Each pose entry:
- `bounding_box`: `{x, y, width, height}` in pixel coordinates (from the detector)
- `score`: detection confidence
- `keypoints`: 17 entries with `x`, `y` (pixel coordinates) and `visibility`
- `skeleton_image` *(optional)*: PNG-encoded skeleton on a black canvas (layout determined by `skeleton_format`)

## Troubleshooting

### Common Issues

1. **Model download fails**: Confirm `github.com/ultralytics/assets/releases` is reachable from the host
2. **`ultralytics` import error**: Re-run `model-compose up` so setup requirements are installed
3. **No poses detected**: Lower `min_confidence`, or verify at least one person is visible in the frame
4. **Low keypoint accuracy on small people**: Switch to a heavier variant — `yolo11s-pose.pt`, `yolo11m-pose.pt`, or `yolo11x-pose.pt`

### Performance Optimization

- **Model Selection**: `yolo11n-pose` for speed, `yolo11x-pose` for accuracy
- **Image Preprocessing**: Very large images are auto-resized by Ultralytics; no manual downscaling needed
- **GPU**: Install a CUDA-enabled `torch` for significant speedup

## Customization

### Choosing a different checkpoint

Point `model.path` / `model.url` at any Ultralytics YOLO pose weights:

```yaml
component:
  model:
    provider: local
    path: yolo11x-pose.pt
    url: https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11x-pose.pt
```

Available sizes (accuracy up, speed down): `yolo11n-pose`, `yolo11s-pose`, `yolo11m-pose`, `yolo11l-pose`, `yolo11x-pose`. The older `yolov8*-pose` family also works.

### When to pick YOLO over BlazePose

- Detecting **many people** in the same frame — YOLO is optimized for multi-instance detection
- Prefer the ubiquitous **COCO 17-point** convention for downstream models
- Don't need 3D keypoints or per-person segmentation masks

For single-person 33-point BlazePose (with optional 3D keypoints and segmentation masks), see the `pose-detection/mediapipe` example.

## Related Examples

- `pose-detection/mediapipe`: MediaPipe BlazePose with 33-point landmarks and optional 3D/segmentation
- `object-detection/yolo`: Same Ultralytics backbone for general object detection
