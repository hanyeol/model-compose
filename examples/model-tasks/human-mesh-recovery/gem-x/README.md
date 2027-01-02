# Human Mesh Recovery Example — GEM-X

This example demonstrates how to recover SOMA body parameters and a posed 3D mesh from a single image using **NVIDIA GEM-X**, exposed through model-compose's `human-mesh-recovery` task.

## Overview

GEM-X regresses the parametric SOMA body model from a cropped person patch using a DINOv3 ViT-H/16+ backbone and a transformer-based pose head. The driver bundles a YOLOX-X person detector so you supply an uncropped RGB image; the detector finds people, produces a square crop per person, and the pose head runs on each crop under a max-side-focal pinhole camera.

Unlike SMPL/SMPL-X-based pipelines, **SOMA is not gated** — both the model weights and the geometry asset bundle are publicly distributed by NVIDIA, so no license agreement or manual download is required for a baseline run.

This workflow returns a structured dict carrying both the recovered pose data and a 3D mesh:

1. **SOMA parameters** — the 76 joint-local rotations + identity/shape coefficients the pose head regresses.
2. **3D joints** — joint positions in camera coordinates (meters).
3. **2D joints** — joint positions projected into the input image (opt-in).
4. **Mesh** — a posed GLB containing the SOMA body vertices and triangle topology, rotated into glTF's +Y-up frame so viewers render the subject upright.
5. **Camera** — the per-crop translation, principal point, and square crop size GEM-X used (opt-in).
6. **Bounding box** and **detector score** — the YOLOX crop the pose head ran against, plus its confidence.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU (Ampere or newer recommended). CPU and MPS are not supported — the ViT-H backbone and the ONNX person detector are CUDA-only paths in this driver.
- A Python environment where GEM-X, `py-soma-x`, and a recent torch can be installed — the first run installs them automatically into the isolated `.venv/gem-x`.

### License

- **GEM-X code**: Apache-2.0 with per-file `LicenseRef-OpenMDW-1.1` exceptions for adapted hand processing and source-camera restoration.
- **GEM-X model weights**: [NVIDIA Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/). Commercial use is permitted under the license terms.
- **SOMA-X assets**: Publicly redistributable under the same NVIDIA Open Model License, pinned to the `v0.3.3` asset revision.
- **YOLOX-X HumanArt detector**: Apache-2.0, sourced from the OpenMMLab `mmpose` release archive.

### Environment Configuration

Navigate to this example directory:
```bash
cd examples/model-tasks/human-mesh-recovery/gem-x
```

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup creates `.venv/gem-x`, installs torch + transformers + `py-soma-x` + the upstream `gem` package from GitHub, and downloads three bundles: the GEM-X body checkpoint from `nvidia/GEM-X` (~2 GB), the SOMA geometry assets from `nvidia/SOMA-X @ v0.3.3` (~200 MB), and the YOLOX HumanArt ONNX archive from OpenMMLab (~370 MB). Artefacts cache under `~/.cache/mindor/models/`. Expect 10-20 minutes before the controller reports ready.

2. **Run the workflow:**

   **Using API:**
   ```bash
   # Minimal call — recover SOMA params, 3D joints, and a GLB mesh
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img"}'

   # Group scene — recover up to 5 people (output still exposes person[0])
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/group.jpg" \
     -F 'input={"image": "@img", "max_person_count": 5}'

   # Add 2D joint projections and the per-crop camera
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img", "return_joints_2d": true, "return_camera": true}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an `image`
   - Optionally set `max_person_count`, toggle `return_joints_2d` / `return_camera`, or lower `min_confidence` for low-light scenes
   - Click "Run Workflow" to view the posed GLB in the 3D viewer and the recovered SOMA metadata / joints alongside it

## Configuration Reference

### Component Fields

| Field              | Description                                                                                                            | Default |
|--------------------|------------------------------------------------------------------------------------------------------------------------|---------|
| `task`             | Must be `human-mesh-recovery`.                                                                                         | —       |
| `driver`           | Must be `custom`.                                                                                                      | —       |
| `family`           | Must be `gem-x`.                                                                                                       | —       |
| `model`            | GEM-X body checkpoint source. Defaults to `nvidia/GEM-X` filtered to `body_s240000.ckpt` + `body_config.json`; override to point at a mirror or pre-downloaded directory. | auto    |
| `soma`             | SOMA 0.3.3 geometry asset bundle. Defaults to `nvidia/SOMA-X @ v0.3.3` on HuggingFace; override with a local path for air-gapped deployments. | auto    |
| `person_detector`  | YOLOX-X HumanArt ONNX. Defaults to the OpenMMLab release archive (auto-extracted); override with a local `.onnx` file or a different detector archive. | auto    |
| `device`           | Compute device. Must resolve to `cuda` — GEM-X does not support CPU or MPS.                                            | `auto`  |

### Action Fields

| Field                     | Description                                                                                            | Default |
|---------------------------|--------------------------------------------------------------------------------------------------------|---------|
| `image`                   | Input image (single, list, or stream).                                                                 | —       |
| `max_person_count`        | Maximum number of people recovered per image, ranked by detector confidence.                           | `1`     |
| `return_joints_3d`        | Whether 3D joint positions (meters, in camera coordinates) are included on each person.                | `true`  |
| `return_joints_2d`        | Whether 2D projected joint positions are included on each person.                                      | `false` |
| `return_vertices`         | Whether raw SOMA vertices are included on each person.                                                 | `false` |
| `return_mesh`             | Whether a posed GLB mesh file is included on each person.                                              | `true`  |
| `return_camera`           | Whether the per-crop camera parameters (translation, principal point, crop size) are included.        | `false` |
| `return_metadata`         | Whether the SOMA parameters regressed by the pose head are included on each person.                    | `true`  |
| `params.min_confidence`   | Detector confidence threshold applied before the pose head is invoked.                                 | `0.5`   |
| `params.rescale_factor`   | Square-crop enlargement applied around each detected person before feeding the pose head.              | `1.2`   |

## Notes

- **Per-image output shape**: The task returns `{"people": [...], "width": W, "height": H}`; the example's workflow then flattens `people[0]` into `mesh`, `metadata`, `joints_3d`, `joints_2d`, `camera`, `bounding_box`, and `score`. `people` is empty when the detector finds no one above `min_confidence` — the flattened fields will be null in that case.
- **SOMA vs SMPL**: GEM-X regresses SOMA parameters, not SMPL. The topology, joint count (76 local rotations), and mesh vertex layout differ from SMPL/SMPL-X, so SOMA output is not drop-in compatible with SMPL retargeting pipelines without re-rigging.
- **GLB orientation**: The exported mesh is rotated 180° around X so glTF viewers (which use +Y up) render the subject upright; GEM-X's internal camera frame is +Y down / +Z forward.
- **Camera model**: GEM-X uses a perspective pinhole camera with a max-side focal estimate (`focal = max(width, height)`) when explicit intrinsics are not provided. The returned translation is in camera coordinates, not world coordinates.
- **Hand and motion support**: This example covers body-only pose recovery from a single image. GEM-X upstream also ships hand (gated `nvidia/EgoHand-v1`) and video motion models; those variants are not wired into this driver yet.
- **Isolated runtime**: The model worker runs in `.venv/gem-x` so GEM-X's torch>=2.10 and `transformers==5.3.0` pins do not clash with the controller's site-packages. The driver refuses to run in the controller's native environment.
- **CUDA is required**: The driver refuses to load on non-CUDA hosts rather than falling back to a broken path.
- **VRAM**: Peak VRAM is ~6-8 GB for a single-person image, ~10-12 GB for a 5-person group scene at 1080p. A 16 GB consumer card handles typical group photography comfortably; the A100 80GB in NVIDIA's model card reflects training, not inference.
- **First run is slow**: Expect 10-20 minutes on first startup for venv provisioning and weight/asset downloads. Subsequent runs reuse the cached venv and artefacts.
