# Image-to-3D Model Task Example

This example demonstrates how to reconstruct a metric 3D scene (world-frame point cloud and per-view cameras, optionally per-view depth and confidence maps) from a set of images using Meta's MapAnything, exposed through model-compose's built-in image-to-3d task.

## Overview

Where TripoSplat *generates* geometry from a single image's implied structure, MapAnything *reconstructs* the metric geometry that an image set already contains. Given one or more unposed images of the same scene, the model runs a single feed-forward transformer pass and produces aligned per-view pointmaps, intrinsics, cam2world poses, depth, and confidence — all in the same world frame, at real-world scale.

This workflow provides local multi-image metric 3D reconstruction that:

1. **Single-Pass Reconstruction**: One forward pass over the full view set returns per-view world-frame 3D points, camera intrinsics, cam2world poses, Z-depth, and pixel confidence. No bundle adjustment, no per-pair matching step.
2. **Metric Scale**: Points come back in real-world units (meters), so downstream measurement, physics, and alignment tasks do not need an extra scale solve.
3. **Flexible Output Selection**: A single request returns a dictionary — the fused world-frame point cloud as `.ply`, per-view camera parameters as a JSON dict, and optionally per-view depth / confidence PNGs. Toggle each with the `return_*` flags.
4. **Edge & Confidence Filtering**: Non-ambiguous masks, depth / normal edge masks, and confidence-percentile thresholds keep the fused point cloud clean without manual post-processing.
5. **Memory-Efficient Inference**: Dense prediction heads run in a memory-efficient mode that lets large view counts fit on consumer GPUs; `amp_dtype: bf16` further halves activation memory on Ampere+ GPUs.
6. **Automatic Model Management**: The MapAnything checkpoint is downloaded from HuggingFace Hub on first run and cached locally.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU. Peak VRAM scales with view count and resolution; bf16 + memory-efficient inference keeps a typical 4–8 view scene within **12-16 GB**. Apple Silicon (MPS) and CPU-only inference are not supported — MapAnything's inference path is CUDA-only.
- A Linux host with a CUDA driver. The first run installs MapAnything's pinned dependencies (uniception, hydra-core, plyfile, pillow-heif, trimesh, …) in a dedicated virtualenv.
- A Python environment where `torch` and MapAnything's ancillary packages can be installed — the first run installs them automatically.
- The default checkpoint `facebook/map-anything-apache` is Apache-2.0 and requires no gated-access handshake. To use the headline `facebook/map-anything` checkpoint (CC-BY-NC-4.0), accept its model-card terms on HuggingFace and set `HF_TOKEN` before starting model-compose.

### Why Local Metric Reconstruction

Compared to cloud-hosted reconstruction services:

**Benefits of Local Processing:**
- **Privacy**: Reference images and reconstructed geometry never leave the machine.
- **Cost**: No per-scene API fees.
- **Iteration**: Filter thresholds, output selection, and precision settings can be tuned freely per call.
- **Pipeline Friendly**: Composes with other model-compose tasks (image-background-removal upstream, file-store downstream, model-3d-converter for `.glb` conversion) for end-to-end capture-to-asset pipelines.

**Trade-offs:**
- **Hardware Requirements**: A CUDA GPU is non-negotiable.
- **First-Run Cost**: The pipeline clones the MapAnything repository, installs its dependencies, and downloads the model checkpoint — expect the controller to take several minutes before it reports ready the first time.
- **License**: The Apache variant is permissive, but the headline `facebook/map-anything` checkpoint is CC-BY-NC — review the model card before commercial use.

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/image-to-3d/map-anything
   ```

2. (Optional) To use the headline CC-BY-NC checkpoint, create `.env` and paste in a HuggingFace access token that can read `facebook/map-anything`:
   ```bash
   cp .env.sample .env
   # edit .env and set HF_TOKEN=hf_xxx
   ```
   Then set `model: facebook/map-anything` in `model-compose.yml`. The default `facebook/map-anything-apache` requires no token.

3. Set `amp_dtype: fp32` in `model-compose.yml` for exact reproducibility, or leave the default `bf16` for a comfortable speed/VRAM trade-off on Ampere+ GPUs.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup clones MapAnything, installs its dependencies, and downloads the model checkpoint. Expect several minutes before the controller reports ready.

2. **Run the workflow with a set of views:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "view0=@/path/to/view_00.png" \
     -F "view1=@/path/to/view_01.png" \
     -F "view2=@/path/to/view_02.png" \
     -F "view3=@/path/to/view_03.png" \
     -F 'input={"image": ["@view0", "@view1", "@view2", "@view3"]}'
   ```

   The response is a JSON object with the requested outputs — the fused world-frame point cloud as a `.ply` stream, per-view camera parameters as an inline JSON dict, and per-view depth / confidence images when their flags are enabled.

3. **Single-image inference** (still produces a world-frame point cloud and a recovered camera):
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "view0=@/path/to/view_00.png" \
     -F 'input={"image": ["@view0"]}'
   ```

4. **Request the whole output set**:
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "view0=@/path/to/view_00.png" \
     -F "view1=@/path/to/view_01.png" \
     -F 'input={"image": ["@view0", "@view1"], "return_depth": true, "return_confidence": true}'
   ```

## Configuration Reference

### Component Fields

| Field                | Description                                                                                 | Default                          |
|----------------------|---------------------------------------------------------------------------------------------|----------------------------------|
| `task`               | Must be `image-to-3d`.                                                                      | —                                |
| `driver`             | Must be `custom`.                                                                           | —                                |
| `family`             | Must be `map-anything`.                                                                     | —                                |
| `model`              | MapAnything model repository (HuggingFace repo or local path).                              | `facebook/map-anything-apache`   |
| `device`             | Compute device. Must resolve to `cuda` — MapAnything does not support CPU or MPS.           | `auto`                           |
| `max_concurrent_count` | Concurrent reconstruction requests served by this component.                              | `1`                              |
| `runtime`            | Set to `virtualenv` so MapAnything's pinned deps are isolated from the controller.          | —                                |

### Action Fields

| Field                              | Description                                                                                           | Default          |
|------------------------------------|-------------------------------------------------------------------------------------------------------|------------------|
| `image`                            | List of image paths / URLs forming one scene. A single image is also accepted.                        | —                |
| `return_points`                    | Include the fused world-frame point cloud `.ply` in the result.                                       | `true`           |
| `return_cameras`                   | Include per-view camera intrinsics and OpenCV cam2world poses as a JSON dict.                         | `true`           |
| `return_depth`                     | Include per-view Z-depth maps as PNG images in the result.                                            | `false`          |
| `return_confidence`                | Include per-view confidence maps as PNG images in the result.                                         | `false`          |
| `params.resize_mode`               | Preprocessing resize strategy: `fixed_mapping`, `longest_side`, `square`, or `fixed_size`.            | `fixed_mapping`  |
| `params.resolution_set`            | Fixed-mapping resolution bucket: `518` or `512`.                                                      | `518`            |
| `params.size`                      | Target size for `longest_side` / `square` / `fixed_size`; ignored for `fixed_mapping`.                | (none)           |
| `params.use_amp`                   | Enable automatic mixed precision during inference.                                                    | `true`           |
| `params.amp_dtype`                 | Mixed-precision dtype: `bf16`, `fp16`, or `fp32`.                                                     | `bf16`           |
| `params.memory_efficient_inference` | Trade speed for peak VRAM in the dense prediction heads.                                             | `true`           |
| `params.minibatch_size`            | Fixed minibatch size for memory-efficient inference; `null` picks adaptively from available memory.   | (adaptive)       |
| `params.apply_mask`                | Apply the non-ambiguous mask to the fused output.                                                     | `true`           |
| `params.mask_edges`                | Additionally mask out depth / normal discontinuities at surface edges.                                | `true`           |
| `params.edge_normal_threshold`     | Normal-edge detection tolerance.                                                                      | `5.0`            |
| `params.edge_depth_threshold`      | Depth-edge detection relative tolerance.                                                              | `0.03`           |
| `params.apply_confidence_mask`     | Drop the lowest-confidence percentile of per-pixel predictions before fusion.                         | `false`          |
| `params.confidence_percentile`     | Bottom percentile removed when `apply_confidence_mask` is enabled.                                    | `10.0`           |
| `params.use_multiview_confidence`  | Replace learned confidence with multi-view depth consistency (extra memory / compute).                | `false`          |

## Notes

- **First run is slow**: The controller creates the `.venv/map-anything` isolated environment, installs MapAnything's pinned dependencies, and downloads the model checkpoint on first startup. Expect several minutes before the controller reports ready. Subsequent runs reuse the cached venv and artefacts.
- **Isolated runtime**: The model worker runs in a dedicated virtualenv (`runtime: virtualenv`) so MapAnything's pinned uniception / plyfile / pillow-heif versions do not clash with the controller's own site-packages.
- **CUDA is required**: MapAnything's inference path hardcodes CUDA tensors; the driver refuses to load on non-CUDA hosts.
- **Metric scale**: Points come back in real-world units. `metric_scaling_factor` is reported per view in the camera JSON — useful when chaining reconstructions across incompatible scales.
- **Cameras as data**: `return_cameras: true` yields the camera dictionary inline in the response — no file is written. Each view has `intrinsics` (3×3), `camera_pose` (4×4 OpenCV cam2world), `cam_quats` (4), `cam_trans` (3), and `metric_scaling_factor`.
- **Point-cloud colors**: Per-point RGB is sampled from the original (normalized-back) image, so the resulting `.ply` is directly viewable in MeshLab, CloudCompare, or any Gaussian-splatting / point-cloud viewer that reads colored PLY.
- **View ordering**: Depth and confidence PNGs are returned in the same order as the input images, so `depth[0]` corresponds to `image[0]`.
- **Single vs. multi-view**: A single image produces one view's point cloud and a recovered camera. Adding more views improves metric scale estimation and inter-view alignment.
