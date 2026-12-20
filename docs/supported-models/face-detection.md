# `face-detection`

Face detection returns per-face bounding boxes plus (depending on the family) a small set of facial keypoints. Pick `insightface` when you need 5-point landmarks and downstream alignment for embeddings/swap, `blazeface` for mobile-class CPU inference, and `yolo` for pure bounding boxes at the usual YOLO cost.

### InsightFace

The InsightFace `antelopev2` / `buffalo_l` packs bundle an SCRFD-10GF detector with ResNet-50/100 recognition weights; both are downloaded automatically on first use.

- **Checkpoints**: `antelopev2` (default) or `buffalo_l` bundle
- **Format / Driver**: `onnx` / `custom` (`insightface`)
- **Devices**: CPU / CUDA (RTX 4090)
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: ~1 GB CPU for the full antelopev2 bundle.
- **License**: MIT.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-detection
    driver: custom
    family: insightface
    model:
      provider: local
      path: ./models/antelopev2
    device: cpu
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
  ```

### BlazeFace (MediaPipe)

MediaPipe BlazeFace short-range: a tiny TFLite detector tuned for selfie-distance faces. Returns a bounding box and 6 keypoints; the driver downloads `blaze_face_short_range.tflite` from Google Cloud Storage on first run.

- **Checkpoints**: `blaze_face_short_range.tflite` (auto-downloaded)
- **Format / Driver**: `tflite` / `custom` (`blazeface`)
- **Devices**: CPU
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: tiny — under 10 MB resident on CPU.
- **License**: Apache-2.0.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-detection
    driver: custom
    family: blazeface
    device: cpu
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
  ```

### YOLO Face (adetailer)

A YOLOv8-based face detector from the `Bingsu/adetailer` hub. Bounding boxes only — no landmarks — but useful when you already run YOLO for other tasks.

- **Checkpoints**: `Bingsu/adetailer/face_yolov8n.pt` (default, auto-downloaded)
- **Format / Driver**: `pt` / `custom` (`yolo`)
- **Devices**: CUDA (RTX 4090) / CPU
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: small — under 100 MB.
- **License**: Apache-2.0 (adetailer weights).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-detection
    driver: custom
    family: yolo
    model: Bingsu/adetailer/face_yolov8n.pt
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
  ```
