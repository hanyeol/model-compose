# `object-detection`

General-purpose object detection — the model returns bounding boxes (and class labels) for every detected object in an image.

### YOLO (Ultralytics)

Ultralytics YOLO is the canonical real-time single-shot detector family; YOLO11 is the current revision and runs well on both CPU and consumer GPUs. Pick a nano/small checkpoint for latency and a larger one (`-s`/`-m`/`-l`/`-x`) for accuracy.

- **Checkpoints**: `yolo11n.pt` (and `yolo11s/m/l/x.pt`, `yolov8n.pt`, etc. from Ultralytics releases)
- **Format / Driver**: `pt` / `custom` (`yolo`)
- **Devices**: CUDA (RTX 4090) / CPU
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: small — YOLO11n is ~6 MB on disk; well under 500 MB resident on CPU or CUDA.
- **License**: AGPL-3.0 (Ultralytics).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: object-detection
    driver: custom
    family: yolo
    model:
      provider: local
      path: ./models/yolo11n.pt
      url: https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
  ```
