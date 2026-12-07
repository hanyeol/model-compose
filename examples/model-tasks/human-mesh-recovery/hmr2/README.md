# Human Mesh Recovery Example — HMR2

This example demonstrates how to recover SMPL body parameters and a posed 3D mesh from a single image using **HMR2.0 (4D-Humans)**, exposed through model-compose's `human-mesh-recovery` task.

## Overview

HMR2 regresses the shape (β), pose (θ), and camera parameters of each person visible in the input image, producing a SMPL-compatible parametric body. The driver bundles ViTDet for person detection so you supply an uncropped RGB image; the detector finds people, crops a square patch around each, and HMR2 runs on the patch.

This workflow returns a structured dict carrying both the recovered pose data and a 3D mesh:

1. **SMPL parameters** (`global_orient`, `body_pose`, `betas`) — the raw regression target, usable downstream for retargeting, animation, or physics.
2. **3D joints** — 44 SMPL joint positions in meters, root-centered.
3. **2D joints** — joint positions projected into the input image (opt-in).
4. **Mesh** — a posed GLB containing the 6890 SMPL vertices and triangle topology, rotated into glTF's +Y-up frame so viewers render the subject upright.
5. **Camera** — HMR2's weak-perspective camera as a focal length + translation + principal point (opt-in).
6. **Bounding box** and **detector score** — the ViTDet crop that HMR2 ran against, plus its confidence.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU. CPU and MPS are not supported — Detectron2 and HMR2's ViT backbone are CUDA-only.
- A Python environment where Detectron2 and the upstream `hmr2` package can be installed — the first run installs them automatically into the isolated `.venv/hmr2`.

### SMPL Body Model (Required)

HMR2 regresses parameters into the SMPL body model, which is gated under the SMPL license. You must download the neutral body-model `.pkl` manually:

1. Register at [smpl.is.tue.mpg.de](https://smpl.is.tue.mpg.de/) and accept the license.
2. Download the SMPL v1.0.0 `basicmodel_neutral_lbs_10_207_0_v1.0.0.pkl` (or the v1.1.0 equivalent) from the "SMPL for Python users" page.
3. Point the component's `smpl_model` at that file. The example YAML expects it at `models/smpl/basicmodel_neutral_lbs_10_207_0_v1.1.0.pkl`.

Without the SMPL file HMR2 fails to initialize at model-load time.

### License

- **HMR2 (4D-Humans)**: MIT License.
- **ViTDet / Detectron2**: Apache 2.0.
- **SMPL body model**: Research-only unless a commercial license is purchased from Max Planck Institute. Review the [SMPL license](https://smpl.is.tue.mpg.de/bodylicense.html) before shipping any product that embeds the model parameters.

### Environment Configuration

Navigate to this example directory:
```bash
cd examples/model-tasks/human-mesh-recovery/hmr2
```

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup creates `.venv/hmr2`, installs torch + Detectron2 + `hmr2`, and downloads the HMR2 bundle (ViT backbone + ViTDet detector + model config, ~2 GB) from the upstream 4D-Humans project page. The cache lives at `~/.cache/mindor/models/hmr2`. Expect 5-15 minutes before the controller reports ready.

2. **Run the workflow:**

   **Using API:**
   ```bash
   # Minimal call — recover SMPL params, 3D joints, and a GLB mesh
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img"}'

   # Group scene — recover up to 5 people (output still exposes person[0])
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/group.jpg" \
     -F 'input={"image": "@img", "max_person_count": 5}'

   # Add 2D joint projections and the weak-perspective camera
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img", "return_joints_2d": true, "return_camera": true}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an `image`
   - Optionally set `max_person_count`, toggle `return_joints_2d` / `return_camera`, or lower `min_confidence` for low-light scenes
   - Click "Run Workflow" to view the posed GLB in the 3D viewer and the recovered SMPL metadata / joints alongside it

## Configuration Reference

### Component Fields

| Field         | Description                                                                           | Default |
|---------------|---------------------------------------------------------------------------------------|---------|
| `task`        | Must be `human-mesh-recovery`.                                                        | —       |
| `driver`      | Must be `custom`.                                                                     | —       |
| `family`      | Must be `hmr2`.                                                                       | —       |
| `model`       | HMR2 bundle source. Defaults to the upstream 4D-Humans tarball cached at `~/.cache/mindor/models/hmr2`; override to point at a mirror or pre-downloaded directory. | auto    |
| `smpl_model`  | Path to the gated SMPL neutral `.pkl` file.                                           | —       |
| `device`      | Compute device. Must resolve to `cuda` — HMR2 does not support CPU or MPS.            | `auto`  |

### Action Fields

| Field                     | Description                                                                                            | Default |
|---------------------------|--------------------------------------------------------------------------------------------------------|---------|
| `image`                   | Input image (single, list, or stream).                                                                 | —       |
| `max_person_count`        | Maximum number of people recovered per image, ranked by detector confidence.                           | `1`     |
| `return_joints_3d`        | Whether 3D joint positions (meters, root-centered) are included on each person.                        | `true`  |
| `return_joints_2d`        | Whether 2D projected joint positions are included on each person.                                      | `false` |
| `return_vertices`         | Whether raw SMPL vertices (6890×3) are included on each person.                                        | `false` |
| `return_mesh`             | Whether a posed GLB mesh file is included on each person.                                              | `true`  |
| `return_camera`           | Whether the weak-perspective camera parameters are included on each person.                            | `false` |
| `return_metadata`         | Whether the SMPL parameters (`global_orient`, `body_pose`, `betas`) are included on each person.       | `true`  |
| `params.min_confidence`   | Detector confidence threshold applied before HMR2 is invoked.                                          | `0.5`   |
| `params.rescale_factor`   | Bounding-box rescale factor applied around each detected person before cropping to the model's input.  | `2.0`   |

## Notes

- **Per-image output shape**: The task returns `{"people": [...], "width": W, "height": H}`; the example's workflow then flattens `people[0]` into `mesh`, `metadata`, `joints_3d`, `joints_2d`, `camera`, `bounding_box`, and `score`. `people` is empty when the detector finds no one above `min_confidence` — the flattened fields will be null in that case.
- **GLB orientation**: The exported mesh is rotated 180° around X so glTF viewers (which use +Y up) render the subject upright; HMR2's internal frame is image-aligned (+Y down).
- **SMPL-only**: HMR2 does not regress hand articulation (MANO) or facial expression (FLAME). A more expressive full-body (SMPL-X) model could be plugged in via another driver family, but is not shipped in this example.
- **Weak-perspective camera**: HMR2's camera is a weak-perspective (scale, tx, ty) estimator in the cropped patch frame, not a full perspective camera in world coordinates. The reported `focal_length` is the training-time constant used to lift joints into meters.
- **Isolated runtime**: The model worker runs in `.venv/hmr2` so Detectron2's torch pin does not clash with the controller's site-packages. The driver refuses to run in the controller's native environment.
- **CUDA is required**: The driver refuses to load on non-CUDA hosts rather than falling back to a broken path.
- **VRAM**: Peak VRAM is ~4 GB for a single-person image, ~6 GB for a 5-person group scene at 1080p. A 12 GB consumer card handles typical group photography comfortably.
- **First run is slow**: Expect 5-15 minutes on first startup for venv provisioning and weight downloads. Subsequent runs reuse the cached venv and artefacts.
