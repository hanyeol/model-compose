# `face-tracking`

Face tracking consumes a stream of video frames and groups per-frame detections into stable per-identity tracks. Pick `insightface` for embedding-based clustering that re-identifies the same person across shots, and `yolo` for a lighter detector + Ultralytics motion tracker that only associates nearby frames.

### InsightFace

Uses the antelopev2 pack's SCRFD detector + ArcFace embeddings, then clusters frame-level detections by cosine similarity so the same person stays grouped into a single track.

- **Checkpoints**: `antelopev2` bundle (auto-downloaded)
- **Format / Driver**: `onnx` / `custom` (`insightface`)
- **Devices**: CPU / CUDA (RTX 4090)
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: ~1 GB CPU for the antelopev2 bundle.
- **License**: MIT.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-tracking
    driver: custom
    family: insightface
    device: cpu
    max_concurrent_count: 1
    action:
      frames: ${input.frames}
      frame_rate: ${input.frame_rate | 2.0}
  ```

### YOLO Face + ByteTrack / BoT-SORT

YOLO face detector (`face_yolov8n.pt` from `Bingsu/adetailer`) plus an Ultralytics motion tracker. Bounding-box only — no identity embeddings — so re-identification across occlusions is weaker than the InsightFace path.

- **Checkpoints**: `Bingsu/adetailer/face_yolov8n.pt` (auto-downloaded)
- **Format / Driver**: `pt` / `custom` (`yolo`)
- **Devices**: CUDA (RTX 4090) / CPU
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: small — under 100 MB.
- **License**: Apache-2.0 (adetailer weights); the YOLO runtime itself is AGPL-3.0.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-tracking
    driver: custom
    family: yolo
    model: Bingsu/adetailer/face_yolov8n.pt
    device: cuda
    max_concurrent_count: 1
    action:
      frames: ${input.frames}
      frame_rate: ${input.frame_rate | 2.0}
      params:
        tracker: bytetrack   # or botsort
  ```
