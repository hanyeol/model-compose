# `pose-tracking`

Pose tracking pairs a per-frame pose detector with an Ultralytics tracker so each person keeps a stable `track_id` across frames — the output is per-track segments plus (optionally) the representative keypoints from each segment's best frame.

### YOLO Pose + ByteTrack / BoT-SORT

Ultralytics YOLO pose checkpoints with the same two built-in trackers as `object-tracking`: ByteTrack (motion-only, lighter) and BoT-SORT (adds a light appearance cue). Consumes a frame stream lazily — no full-video buffering.

- **Checkpoints**: `yolo11n-pose.pt`, `yolov8n-pose.pt`, `-s/m/l/x-pose.pt`
- **Format / Driver**: `pt` / `custom` (`yolo`)
- **Devices**: CUDA (RTX 4090)
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: small — same as pose-detection; tracker state is negligible.
- **License**: AGPL-3.0 (Ultralytics).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: pose-tracking
    driver: custom
    family: yolo
    model:
      provider: local
      url: https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n-pose.pt
    device: cuda
    max_concurrent_count: 1
    action:
      frames: ${input.frames}
      frame_rate: ${input.frame_rate | 6.0}
      params:
        tracker: bytetrack   # or botsort
  ```
