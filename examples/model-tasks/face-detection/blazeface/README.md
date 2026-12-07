# Face Detection Model Task Example

This example demonstrates how to detect faces in an image using MediaPipe BlazeFace via model-compose's built-in `face-detection` task, providing fast on-device face detection with optional 6-point keypoints.

## Overview

This workflow provides local face detection that:

1. **Local Face Detection Model**: Runs Google's MediaPipe BlazeFace (short-range) locally without external APIs
2. **Bounding Boxes**: Returns an axis-aligned bounding box and detection score per face
3. **Optional Keypoints**: Returns 6-point face keypoints (eyes, nose tip, mouth, ear tragions) when requested
4. **Fast On-Device Inference**: Optimized for CPU; suitable for real-time pipelines on commodity hardware
5. **Automatic Model Management**: Downloads the `blaze_face_short_range.tflite` task file on first use and reuses the cached copy

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources to run MediaPipe (recommended: 4GB+ RAM)
- Python environment with `mediapipe` and `Pillow` (installed automatically on first run)

### Model Setup

The `blaze_face_short_range.tflite` task file is downloaded automatically on first run from Google's MediaPipe model store and cached under `~/.cache/mindor/models/mediapipe/`. No manual setup is required.

To use a pre-downloaded copy, uncomment the `model:` block in `model-compose.yml` and point `path` at your local file.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "return_landmarks": true}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an `image` file and optionally enable `return_landmarks`
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "return_landmarks": true}'
   ```

## Component Details

### Face Detection Model Component
- **Type**: Model component with `face-detection` task
- **Family**: `blazeface`
- **Model**: `blaze_face_short_range.tflite` (auto-downloaded on first run)
- **Features**:
  - Short-range BlazeFace detector tuned for faces within ~2 m of the camera
  - Optional 6-point keypoints per face
  - CPU-friendly inference with low latency
  - Serial execution (`max_concurrent_count: 1`) to keep memory bounded

### Model Information: BlazeFace short-range (MediaPipe)
- **Developer**: Google MediaPipe
- **Type**: On-device face detection
- **Keypoints**: 6-point (right eye, left eye, nose tip, mouth, right ear tragion, left ear tragion)
- **License**: Apache 2.0

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `image` | image | Yes | - | Input image file (JPEG, PNG, etc.) |
| `max_detection_count` | int | No | 0 | Maximum number of faces returned; 0 means unbounded |
| `min_confidence` | float | No | 0.5 | Minimum detection confidence (0.0 - 1.0) |
| `crop_margin_ratio` | float | No | 0.0 | Extra margin added around each returned bounding box, as a ratio of box size |
| `return_landmarks` | bool | No | false | Include 6-point keypoints per face |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `faces` | array | One entry per detected face with `bounding_box`, `score`, and optional `landmarks` |
| `width` | int | Width of the analyzed image in pixels |
| `height` | int | Height of the analyzed image in pixels |

## Troubleshooting

### Common Issues

1. **No face detected**: Lower `min_confidence`; the short-range detector expects faces within ~2 m of the camera
2. **`mediapipe` Import Error**: Ensure Python 3.9+; re-run `model-compose up` so setup requirements are installed
3. **Model download fails**: Confirm `storage.googleapis.com` is reachable from the host
4. **Small faces missed**: BlazeFace short-range is tuned for close-range faces; for distant faces switch to the full-range variant

### Performance Optimization

- **CPU is enough**: BlazeFace is designed for real-time on-device inference and does not require a GPU
- **Image preprocessing**: Downscale very large images before submission — BlazeFace does not benefit from resolutions above ~640px on the long side
- **Concurrent requests**: Increase `max_concurrent_count` if CPU cores are idle

## Customization

### Switching to Full-Range Detector

Point `model.url` at the full-range checkpoint for faces beyond ~2 m:

```yaml
component:
  model:
    provider: local
    url: https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_full_range/float16/1/blaze_face_full_range.tflite
```

## Related Examples

- `face-detection/insightface`: Heavier detector with 5-point landmarks and optional gender/age
- `hand-detection/blazehand`: MediaPipe hand landmarker on the same runtime
- `pose-detection/mediapipe`: MediaPipe BlazePose on the same runtime
