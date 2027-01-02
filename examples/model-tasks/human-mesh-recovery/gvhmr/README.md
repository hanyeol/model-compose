# Human Mesh Recovery Example — GVHMR

This example demonstrates how to recover per-frame SMPL-X parameters and a gravity-aligned world camera trajectory from a monocular video using **GVHMR** (ZJU3DV, SIGGRAPH Asia 2024), exposed through model-compose's `human-mesh-recovery` task.

## Overview

GVHMR regresses world-grounded 4D human motion from monocular video in a Gravity-View coordinate system — it outputs per-frame SMPL-X parameters together with a camera path that is consistent with the gravity direction of the real world, not just the camera axis. The driver does not run its own person detector or 2D keypoint network; it consumes the output of an upstream `pose-tracking` component and only runs the internal HMR2 ViT feature extractor + SimpleVO two-view camera solver before invoking the SMPL-X motion network.

The example ships a three-stage workflow:

1. **Frame extraction** — `ffmpeg` samples video frames at a fixed interval.
2. **Pose tracking** — YOLO11x-pose emits per-frame bounding boxes + COCO-17 keypoints for one subject.
3. **GVHMR recovery** — consumes the frame stream + the tracker's detections, emits a temporal SMPL-X solution.

The workflow returns a structured dict carrying per-frame pose data and an optional scene-level camera summary:

1. **`poses[]`** — one entry per sampled frame, each containing:
   - `timestamp` in seconds.
   - **SMPL-X parameters** (`global_orient`, `body_pose`, `betas`, `transl`) — the raw regression target, usable downstream for retargeting and animation.
   - **3D joints** — SMPL-X joint positions in the world frame.
   - **2D keypoints** — projected into the input frame (opt-in).
   - **Vertices** — raw SMPL-X vertex positions (opt-in).
   - **Mesh** — a posed GLB file per frame, rotated into glTF's +Y-up frame.
2. **`camera`** — the estimated full-image intrinsics matrix and whether the trajectory used a static-camera assumption (opt-in).
3. **`frame_count`, `width`, `height`** — shape metadata for the consumed clip.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU (the example assumes RTX 4090-class hardware). CPU and MPS are not supported — GVHMR's HMR2 ViT backbone and SMPL-X forward path are CUDA-only.
- `ffmpeg` installed on PATH for the frame-extractor component.
- A Python environment where the upstream `gvhmr` package (vendoring pytorch3d + HMR2 ViT) and `pycolmap` can be installed — the first run installs them automatically into the isolated `.venv/gvhmr`.

### SMPL-X Body Model (Required)

GVHMR regresses parameters into the SMPL-X body model, which is gated under the SMPL-X license. You must download the neutral body-model `.npz` manually:

1. Register at [smpl-x.is.tue.mpg.de](https://smpl-x.is.tue.mpg.de/) and accept the license.
2. Download the SMPL-X neutral model (`SMPLX_NEUTRAL.npz`).
3. Point the component's `smplx` at the directory containing the file. The example YAML expects it at `models/smplx`.

Without the SMPL-X file GVHMR fails to initialize at model-load time.

### Pose-Tracking Worker

The example YAML defines a `pose-tracker` component configured with a `runtime.remote` block targeting a remote `brain-wave` host. That host is specific to this repository's development environment — for your own runs, **delete the `remote:` block** (or replace it with a local path) so the tracker runs alongside the rest of the workflow in `.venv/yolo` on your machine.

### License

- **GVHMR code**: MIT License (see the `zju3dv/GVHMR` upstream).
- **SMPL-X body model**: Research-only unless a commercial license is purchased from Max Planck Institute. Review the [SMPL-X license](https://smpl-x.is.tue.mpg.de/modellicense.html) before shipping any product that embeds the model parameters.
- **Ultralytics YOLO11**: AGPL-3.0. Review the [Ultralytics license](https://www.ultralytics.com/license) before shipping.

### Environment Configuration

Navigate to this example directory:
```bash
cd examples/model-tasks/human-mesh-recovery/gvhmr
```

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup creates `.venv/gvhmr` and `.venv/yolo`, installs torch + the upstream `gvhmr` package + `pycolmap` + `yacs`, and downloads the GVHMR bundle from the `camenduru/GVHMR` HuggingFace mirror (~3 GB — GVHMR checkpoints + HMR2 ViT + VitPose + YOLO + DPVO assets). The YOLO tracker separately pulls `yolo11x-pose.pt` (~100 MB) from the Ultralytics release page. Artefacts cache under `~/.cache/mindor/models/`. Expect 10-20 minutes before the controller reports ready.

2. **Run the workflow:**

   **Using API:**
   ```bash
   # Minimal call — recover per-frame SMPL-X params, 3D joints, GLB sequence, and camera trajectory
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/clip.mp4" \
     -F 'input={"video": "@vid"}'

   # Tripod shot — disable the SimpleVO camera solver (the world trajectory stays aligned with the initial pose)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/tripod.mp4" \
     -F 'input={"video": "@vid", "static_camera": true}'

   # Higher sample rate — extract every frame instead of every second
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/clip.mp4" \
     -F 'input={"video": "@vid", "frame_interval": 1, "sampled_frame_rate": 30.0}'

   # Select a specific tracked subject in multi-person footage (otherwise the longest track is picked)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/crowd.mp4" \
     -F 'input={"video": "@vid", "track_id": 3}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload a `video`
   - Optionally set `frame_interval`, `sampled_frame_rate`, toggle `static_camera`, or pick a `track_id` for crowded scenes
   - Click "Run Workflow" to download the JSON payload containing per-frame meshes + trajectory

## Configuration Reference

### Component Fields (`gvhmr`)

| Field        | Description                                                                                                            | Default |
|--------------|------------------------------------------------------------------------------------------------------------------------|---------|
| `task`       | Must be `human-mesh-recovery`.                                                                                         | —       |
| `driver`     | Must be `custom`.                                                                                                      | —       |
| `family`     | Must be `gvhmr`.                                                                                                       | —       |
| `model`      | GVHMR bundle source. Defaults to `camenduru/GVHMR`; override to point at `ryanrudes/gvhmr`, your own mirror, or a pre-downloaded directory. | auto    |
| `smplx`      | Directory holding the gated `SMPLX_NEUTRAL.npz`.                                                                       | —       |
| `device`     | Compute device. Must resolve to `cuda` — GVHMR does not support CPU or MPS.                                            | `auto`  |

### Action Fields (`gvhmr`)

| Field                     | Description                                                                                                            | Default |
|---------------------------|------------------------------------------------------------------------------------------------------------------------|---------|
| `frames`                  | Ordered frame images for one video (typically the output of a `video-frame-extractor` component).                      | —       |
| `tracks`                  | Per-frame pose-tracking detections (bounding box + COCO-17 keypoints); reuse the output of a `pose-tracking` component with `return_detections: true` and `return_keypoints: true`. | —       |
| `frame_rate`              | Sampled frames per second; required when `timestamps` is unset.                                                        | —       |
| `timestamps`              | Explicit per-frame timestamps in seconds; overrides `frame_rate` when set.                                             | `null`  |
| `return_joints_3d`        | Whether 3D joint positions (meters, world frame) are included on each frame.                                           | `true`  |
| `return_vertices`         | Whether raw SMPL-X vertex positions are included on each frame.                                                        | `false` |
| `return_mesh`             | Whether a posed GLB file is included on each frame.                                                                    | `true`  |
| `return_camera`           | Whether the clip-level camera intrinsics are included in the result.                                                   | `true`  |
| `return_metadata`         | Whether the SMPL-X parameters (`global_orient`, `body_pose`, `betas`, `transl`) are included on each frame.            | `true`  |
| `params.min_confidence`   | Minimum confidence a returned detection must reach (forwarded through the shared base action schema).                  | `0.5`   |
| `params.static_camera`    | Treat the input as shot from a tripod; disables the SimpleVO two-view camera solver and pins the world trajectory to the initial pose. | `false` |
| `params.focal_length`     | Full-frame-equivalent focal length in mm. Unset lets the pipeline estimate from frame size.                            | `null`  |
| `params.track_id`         | Pose-tracking track id to recover. Unset picks the longest track.                                                      | `null`  |

## Notes

- **Per-clip output shape**: The task returns `{"poses": [...], "frame_count": N, "width": W, "height": H, "camera": {...}}`. Each `poses[i]` carries a `timestamp` plus whichever of `metadata`, `joints_3d`, `vertices`, `mesh` the action requested. The driver errors out if the tracker yields zero detections — GVHMR requires at least one tracked person.
- **World coordinates, not camera coordinates**: Unlike HMR2 (which outputs poses in the camera frame), GVHMR returns SMPL-X parameters and joints in a gravity-aligned world frame. The SimpleVO solver produces the camera-to-world rotation sequence used by the motion network.
- **Mesh filenames**: Each per-frame GLB is named `mesh_0000.glb`, `mesh_0001.glb`, ... in frame order so downstream consumers can stitch them into an animated sequence.
- **Static-camera fast path**: Setting `static_camera: true` skips SimpleVO's SIFT + two-view solver, which is the slowest non-learned stage. Use it for tripod/handheld-stable shots; motion solves still handle subject movement.
- **Track gap filling**: When the pose-tracker misses a frame, the driver holds the last observed pose forward. For long gaps this biases the motion solver — prefer dense tracker output (low frame interval + strong detector confidence).
- **GLB orientation**: Exported meshes are rotated 180° around X so glTF viewers (which use +Y up) render the subject upright; GVHMR's internal world frame is +Y down.
- **Isolated runtime**: The model worker runs in `.venv/gvhmr` so `gvhmr`'s vendored pytorch3d + HMR2 ViT pins do not clash with the controller's site-packages. The pose-tracker uses its own `.venv/yolo` for the same reason.
- **CUDA is required**: Both GPU workers refuse to load on non-CUDA hosts rather than falling back to a broken path.
- **VRAM**: Peak VRAM is ~4-6 GB for a 300-frame 1080p clip on the GVHMR worker; the pose tracker adds ~2 GB on its own GPU. The two workers can co-locate on one 16 GB card if you drop the `remote:` block and share the device.
- **First run is slow**: Expect 10-20 minutes on first startup for venv provisioning and weight downloads. Subsequent runs reuse the cached venv and artefacts.
