# Face Detection Model Task Example (YOLO)

This example demonstrates how to detect faces in an image using a YOLOv8 face detector via model-compose's built-in `face-detection` task, providing fast, lightweight, bounding-box-only face detection.

## Overview

This workflow provides local face detection that:

1. **Local Face Detection Model**: Runs a YOLOv8-based face detector (`Bingsu/adetailer` face_yolov8n) locally without external APIs
2. **Bounding Boxes Only**: Returns an axis-aligned bounding box and detection score per face
3. **No Landmarks / No Attributes**: This family does not produce facial landmarks, gender, or age — if you need those, use the `face-detection/insightface` example
4. **Lightweight and Fast**: Smaller model and lower CPU cost than InsightFace for pure bounding-box detection
5. **Automatic Model Management**: Fetches the checkpoint on first run and reuses the cached copy afterward

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources to run the detector (recommended: 2GB+ RAM)
- Python environment with `ultralytics` and `opencv-python` (installed automatically on first run)

### Model Setup

The default checkpoint `Bingsu/adetailer/face_yolov8n.pt` is downloaded automatically on first run from the Hugging Face Hub and cached under the standard Hugging Face cache directory. No manual setup is required.

To use a pre-downloaded checkpoint, uncomment the `model:` block in `model-compose.yml` and point `path` at your local `.pt` file.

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
     -F 'input={"image": "@image"}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an `image` file and optionally adjust `min_confidence` or `max_detection_count`
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg"}'
   ```

## Component Details

### Face Detection Model Component
- **Type**: Model component with `face-detection` task
- **Family**: `yolo` (Ultralytics backend)
- **Model**: `Bingsu/adetailer` face_yolov8n (auto-downloaded on first run)
- **Features**:
  - YOLOv8 nano face detector — small, fast, CPU-friendly
  - Bounding boxes with per-face confidence score
  - Serial execution (`max_concurrent_count: 1`) to keep memory bounded
  - `return_landmarks: false` is enforced — YOLO face detectors do not predict landmarks

### Model Information: face_yolov8n (adetailer)
- **Provider**: `Bingsu/adetailer` on Hugging Face Hub
- **Detector**: YOLOv8 nano trained on face data
- **Landmarks**: Not supported
- **License**: See the model card on Hugging Face Hub

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `image` | image | Yes | - | Input image file (JPEG, PNG, etc.) |
| `max_detection_count` | int | No | 0 | Maximum number of faces returned; 0 means unbounded |
| `min_confidence` | float | No | 0.5 | Minimum detection confidence (0.0 - 1.0) |
| `crop_margin_ratio` | float | No | 0.0 | Extra margin added around each returned bounding box, as a ratio of box size |
| `detection_size` | int | No | 640 | Longer-side resize before detection; larger values improve recall on small faces |
| `iou_threshold` | float | No | 0.45 | IoU threshold for non-maximum suppression (NMS) |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `faces` | array | One entry per detected face with `bounding_box` and `score` |
| `width` | int | Width of the analyzed image in pixels |
| `height` | int | Height of the analyzed image in pixels |

## Troubleshooting

### Common Issues

1. **No face detected**: Lower `min_confidence`, increase `detection_size`, or verify the subject is clearly visible
2. **Checkpoint not found**: The first run downloads it automatically; confirm `huggingface.co` is reachable
3. **ultralytics install fails**: Ensure your Python version is supported (3.8+) and that `pip` is up to date
4. **Duplicate boxes on the same face**: Lower `iou_threshold` to apply more aggressive NMS

### Performance Optimization

- **GPU**: Install a CUDA-enabled PyTorch build for faster inference on NVIDIA hardware
- **Detection Size**: Reduce `detection_size` (e.g. 416) for lower latency; raise it (e.g. 960) for better small-face recall
- **Concurrent Requests**: Increase `max_concurrent_count` only if memory allows

## Related Examples

- `face-detection/insightface`: Richer detector with 5-point landmarks and optional gender/age
- `face-detection/mediapipe`: Lightweight on-device detector with 6-point keypoints
