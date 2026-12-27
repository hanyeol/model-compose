# `object-tracking`

Object tracking pairs a per-frame detector with a lightweight tracker to assign a stable `track_id` to each object across a video.

### YOLO + ByteTrack / BoT-SORT

Ultralytics YOLO ships two built-in trackers: ByteTrack (lighter, motion-only) and BoT-SORT (adds a ReID-light appearance cue that helps across brief occlusions). Same checkpoints as `object-detection`.

- **Checkpoints**: any Ultralytics detection checkpoint (`yolo11n.pt`, `yolo11s.pt`, `yolov8n.pt`, ...)
- **Format / Driver**: `pt` / `custom` (`yolo`)
- **Devices**: CUDA (RTX 4090) / CPU
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: small — same as detection; the tracker state is negligible.
- **License**: AGPL-3.0 (Ultralytics).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: object-tracking
    driver: custom
    family: yolo
    model:
      provider: local
      path: ./models/yolov8n.pt
    device: cuda
    max_concurrent_count: 1
    action:
      video: ${input.video as video}
      tracker: bytetrack   # or botsort
  ```
