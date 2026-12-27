# `pose-detection`

Pose detection returns per-person body keypoints from a single image. Pick `blazepose` for a tiny TFLite model that runs comfortably on CPU and includes optional 3D keypoints and a segmentation mask, and `yolo` for a GPU-friendly top-down model that scales with more people on screen.

### BlazePose (MediaPipe)

MediaPipe Pose Landmarker — a two-stage TFLite pipeline (person detector + 33-point landmarker). The `_lite` bundle is used by default; `_full` / `_heavy` are drop-in replacements for more accuracy at higher cost.

- **Checkpoints**: `pose_landmarker_lite.task` (auto-downloaded from MediaPipe's model store)
- **Format / Driver**: `task` / `custom` (`blazepose`)
- **Devices**: CPU
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: tiny — under 20 MB CPU for the lite bundle.
- **License**: Apache-2.0.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: pose-detection
    driver: custom
    family: blazepose
    device: cpu
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      return_keypoints_3d: false
  ```

### YOLO Pose

Ultralytics YOLO pose checkpoints (`yolo11n-pose.pt`, `yolov8n-pose.pt`, ...) — COCO 17-point keypoints with the same scaling story as the detection family.

- **Checkpoints**: `yolo11n-pose.pt` (and `yolov8n-pose.pt`, `-s/m/l/x-pose.pt`)
- **Format / Driver**: `pt` / `custom` (`yolo`)
- **Devices**: CUDA (RTX 4090) / CPU
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: small — YOLO11n-pose is under 20 MB on disk.
- **License**: AGPL-3.0 (Ultralytics).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: pose-detection
    driver: custom
    family: yolo
    model:
      provider: local
      path: yolo11n-pose.pt
      url: https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n-pose.pt
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
  ```
