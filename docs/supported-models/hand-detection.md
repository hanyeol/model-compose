# `hand-detection`

Hand detection returns per-hand bounding boxes, 21 2D/3D landmarks, and handedness (left/right) with a confidence score.

### BlazeHand (MediaPipe Hand Landmarker)

MediaPipe Hand Landmarker — a palm detector plus a 21-keypoint landmarker, bundled into a single `hand_landmarker.task` TFLite file. The driver downloads the default bundle from MediaPipe's model store on first use.

- **Checkpoints**: `hand_landmarker.task` (auto-downloaded)
- **Format / Driver**: `task` / `custom` (`blazehand`)
- **Devices**: CPU
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: tiny — under 10 MB CPU for the FP16 bundle.
- **License**: Apache-2.0.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: hand-detection
    driver: custom
    family: blazehand
    device: cpu
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      max_detection_count: 2
      return_keypoints_3d: false
  ```
