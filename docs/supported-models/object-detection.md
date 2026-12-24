# `object-detection`

General-purpose object detection — the model returns bounding boxes (and class labels) for every detected object in an image.

### OWLv2

Google's open-vocabulary detector — detects objects named by free-text queries instead of a fixed class list. Preferred when the subject is unlikely to appear in COCO classes (e.g. "a red polo shirt", "a Buddha statue").

- **Checkpoints**: `google/owlv2-base-patch16-ensemble`, `google/owlv2-large-patch14-ensemble`
- **Format / Driver**: `safetensors` / `huggingface` (`owlv2`)
- **Devices**: CPU / CUDA (RTX 4090 class) / MPS
- **Runtime**: `native`
- **Demands (estimated)**: ~1 GB VRAM for base-ensemble; ~4 GB for large-ensemble
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: object-detection
    driver: huggingface
    architecture: owlv2
    model: google/owlv2-base-patch16-ensemble
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      labels: ${input.labels as list}
      params:
        min_confidence: 0.1
        iou_threshold: 0.3
  ```

### OWLViT

The original OWL-ViT — same open-vocabulary detection surface as OWLv2, with a smaller footprint and slightly weaker accuracy. Pick this if OWLv2 is overkill or when matching an older pipeline.

- **Checkpoints**: `google/owlvit-base-patch32`, `google/owlvit-base-patch16`, `google/owlvit-large-patch14`
- **Format / Driver**: `safetensors` / `huggingface` (`owlvit`)
- **Devices**: CPU / CUDA (RTX 4090 class) / MPS
- **Runtime**: `native`
- **Demands (estimated)**: ~0.5 GB VRAM for base; ~2 GB for large
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: object-detection
    driver: huggingface
    architecture: owlvit
    model: google/owlvit-base-patch32
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      labels: ${input.labels as list}
      params:
        min_confidence: 0.1
        iou_threshold: 0.3
  ```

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
