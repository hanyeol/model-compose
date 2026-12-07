# Face Detection Model Task Example

This example demonstrates how to detect faces in an image using InsightFace via model-compose's built-in `face-detection` task, providing offline face detection with optional 5-point landmarks and gender/age predictions.

## Overview

This workflow provides local face detection that:

1. **Local Face Detection Model**: Runs InsightFace's `antelopev2` model pack locally without external APIs
2. **Bounding Boxes**: Returns an axis-aligned bounding box and detection score per face
3. **Optional Landmarks**: Returns 5-point facial landmarks (eyes, nose, mouth corners) when requested
4. **Optional Gender/Age**: Returns gender and age estimates when requested (model pack ships the submodels)
5. **Automatic Model Management**: Fetches the `antelopev2` pack on first run and reuses the cached copy afterward

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources to run onnxruntime (recommended: 4GB+ RAM)
- Python environment with `insightface`, `opencv-python`, and `onnxruntime` (installed automatically on first run)

### Model Setup

The `antelopev2` pack is downloaded automatically on first run from the InsightFace GitHub release and cached under `~/.cache/mindor/models/insightface/antelopev2/`. The pack contains:

```
antelopev2/
├── 1k3d68.onnx
├── 2d106det.onnx
├── genderage.onnx
├── glintr100.onnx
└── scrfd_10g_bnkps.onnx
```

To use a pre-downloaded copy, uncomment the `model:` block in `model-compose.yml` and point `path` at your local directory.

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
   - Upload an `image` file and optionally enable `return_landmarks` / `return_gender_age`
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "return_landmarks": true}'
   ```

## Component Details

### Face Detection Model Component
- **Type**: Model component with `face-detection` task
- **Family**: `insightface`
- **Model**: `antelopev2` pack (auto-downloaded on first run)
- **Features**:
  - SCRFD-10G detector with 5-point landmarks
  - Optional gender and age estimation via `genderage.onnx`
  - CPU or GPU inference via onnxruntime
  - Serial execution (`max_concurrent_count: 1`) to keep GPU memory bounded

### Model Information: antelopev2 (InsightFace)
- **Provider**: InsightFace
- **Detector**: SCRFD-10G (`scrfd_10g_bnkps.onnx`)
- **Landmarks**: 5-point (eyes, nose, mouth corners)
- **License**: Non-commercial research use only

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `image` | image | Yes | - | Input image file (JPEG, PNG, etc.) |
| `max_detection_count` | int | No | 0 | Maximum number of faces returned; 0 means unbounded |
| `min_confidence` | float | No | 0.5 | Minimum detection confidence (0.0 - 1.0) |
| `crop_margin_ratio` | float | No | 0.0 | Extra margin added around each returned bounding box, as a ratio of box size |
| `return_landmarks` | bool | No | false | Include 5-point landmarks per face |
| `return_gender_age` | bool | No | false | Include gender (`"male"`/`"female"`) and integer age per face |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `faces` | array | One entry per detected face with `bounding_box`, `score`, and optional `landmarks` / `gender` / `age` |
| `width` | int | Width of the analyzed image in pixels |
| `height` | int | Height of the analyzed image in pixels |

## Troubleshooting

### Common Issues

1. **No face detected**: Lower `min_confidence` or verify the subject is clearly visible
2. **Model files not found**: The first run downloads the pack automatically; confirm `github.com/deepinsight/insightface/releases` is reachable
3. **onnxruntime install fails**: On some platforms you may need `onnxruntime-gpu` or `onnxruntime-silicon` explicitly
4. **Slow first run**: Model loading takes several seconds — subsequent inferences are faster

### Performance Optimization

- **GPU**: Install `onnxruntime-gpu` (CUDA) or `onnxruntime-silicon` (Apple) for faster inference
- **Detection Size**: Larger `detection_size` improves recall on small faces at the cost of latency
- **Concurrent Requests**: Increase `max_concurrent_count` only if GPU memory allows

## Related Examples

- `face-detection/mediapipe`: Lightweight on-device detector with 6-point keypoints
- `face-embedding/insightface`: Extract identity embeddings using the same pack
- `face-tracking/insightface`: Track and cluster identities across video frames
