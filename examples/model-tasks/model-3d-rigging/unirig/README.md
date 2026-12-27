# Auto-Rigging Model Task Example

This example demonstrates how to turn an existing 3D mesh into a fully rigged GLB (with skeleton bones and per-vertex skin weights) using UniRig, exposed through model-compose's `model-3d-rigging` task.

## Overview

This workflow provides local auto-rigging of an arbitrary 3D mesh that:

1. **Local UniRig Pipeline**: Runs UniRig's three-stage inference — skeleton prediction, skin-weight prediction, and merge — end-to-end, with no external API.
2. **Rigged Mesh**: The output GLB carries bones, hierarchical parents, and per-vertex skin weights baked into a standard glTF skinned mesh — drop it into Blender, Unity, Unreal, or three.js and drive it with any motion clip.
3. **Unified Categories**: A single model handles humans, animals, and general articulated objects — no category flag required.
4. **Automatic Model Management**: UniRig weights are downloaded from the `VAST-AI/UniRig` HuggingFace Hub snapshot on first run and cached locally.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU with **at least 8 GB VRAM** (per upstream guidance). Apple Silicon (MPS) and CPU-only inference are not supported — UniRig's spconv / flash-attn kernels are CUDA-only.
- A Linux host with the CUDA toolkit installed (matching the torch build). The first run builds flash-attn and spconv against nvcc, which requires the toolkit rather than just the runtime.
- Python 3.11 is recommended by upstream.
- A working `bash` on PATH. The driver orchestrates UniRig's inference through its official `launch/inference/*.sh` entry points, so `bash` must be available. This is the standard Linux/macOS setup; Windows is not supported.
- (Optional but recommended for `.vrm` inputs) a headless Blender installation that UniRig's extractor can shell out to — see the upstream README.

### Why Local Auto-Rigging

Compared to cloud-hosted auto-rigging services:

**Benefits of Local Processing:**
- **Privacy**: Source meshes and generated rigs never leave the machine.
- **Cost**: No per-rig API fees.
- **Reproducibility**: Fix the `seed` and the same mesh produces the same rig across runs.
- **Pipeline Friendly**: Composes with other model-compose tasks (`model-3d-converter`, `image-to-3d`, `file-store`) for end-to-end asset pipelines that end in a rigged GLB.

**Trade-offs:**
- **Hardware Requirements**: Non-negotiable CUDA GPU with 8 GB VRAM.
- **First-Run Cost**: The driver clones the UniRig repo, installs its pinned dependencies (numpy==1.26.4, lightning, flash-attn, spconv, transformers, trimesh, etc.), compiles CUDA kernels, and downloads the UniRig weights snapshot. Expect 15-20 minutes before the controller reports ready the first time.
- **License**: UniRig and the `VAST-AI/UniRig` weights each carry their own license. Review before commercial use.

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/model-3d-rigging/unirig
   ```

2. No HuggingFace token is required by default — the `VAST-AI/UniRig` snapshot is publicly downloadable. If you host behind an authenticated mirror, set `HF_TOKEN` in a `.env` file the usual way.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup clones UniRig, installs its dependencies, compiles CUDA kernels, and downloads the weights snapshot. Expect 15-20 minutes before the controller reports ready.

2. **Run the workflow:**

   **Using API:**
   ```bash
   # Minimal call — generate a rigged GLB from a source mesh
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "mesh=@/path/to/character.glb" \
     -F 'input={"model_3d": "@mesh"}' \
     -o response.json

   # Reproducible rigging with a fixed seed
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "mesh=@/path/to/character.glb" \
     -F 'input={"model_3d": "@mesh", "seed": 42}' \
     -o response.json

   # Also return the raw skeleton FBX and the skin-weighted FBX alongside the merged GLB
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "mesh=@/path/to/character.glb" \
     -F 'input={"model_3d": "@mesh", "return_skeleton": true, "return_skin": true}' \
     -o response.json
   ```

   The response is a JSON object referencing the requested 3D resources — `mesh` by default — which can be streamed or downloaded via the returned URLs.

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload a `model_3d` (OBJ, FBX, GLB, or VRM)
   - Optionally set `seed` for reproducibility
   - Click "Run Workflow" to receive `rigged.glb`

## Configuration Reference

### Component Fields

| Field    | Description                                                                 | Default |
|----------|-----------------------------------------------------------------------------|---------|
| `task`   | Must be `model-3d-rigging`.                                                 | —       |
| `driver` | Must be `custom`.                                                           | —       |
| `family` | Must be `unirig`.                                                           | —       |
| `model`  | UniRig weights snapshot (HuggingFace repo or local path).                   | —       |
| `device` | Compute device. Must resolve to `cuda` — UniRig does not support CPU / MPS. | `auto`  |

### Action Fields

| Field                 | Description                                                                               | Default   |
|-----------------------|-------------------------------------------------------------------------------------------|-----------|
| `model_3d`            | Input 3D mesh file (OBJ, FBX, GLB, VRM).                                                  | —         |
| `seed`                | Random seed for reproducibility. Leave unset to use UniRig's default of `12345`.          | (none)    |
| `batch_size`          | Number of inputs processed per batch when the input is a list or stream.                  | `1`       |
| `return_mesh`         | Include the merged rigged GLB (skeleton + skin weights baked into the source mesh).       | `true`    |
| `return_skeleton`     | Include the skeleton-only FBX produced by stage 1.                                        | `false`   |
| `return_skin`         | Include the skin-weighted FBX produced by stage 2.                                        | `false`   |

## Notes

- **First run is slow**: The controller creates the `.venv/unirig` isolated environment, clones UniRig, installs its pinned dependencies, compiles CUDA kernels, and downloads the UniRig HF snapshot. Expect 15-20 minutes before the controller reports ready. Subsequent runs reuse the cached venv and artefacts.
- **Isolated runtime**: The model worker runs in a dedicated virtualenv (`runtime.type: virtualenv`) so UniRig's `numpy==1.26.4` pin and its CUDA-specific extensions do not clash with the controller's site-packages.
- **CUDA is required**: UniRig's spconv and flash-attn kernels require CUDA; the driver refuses to load on non-CUDA hosts rather than silently falling back to a broken path.
- **Three-stage pipeline**: Every request runs UniRig's full official pipeline — skeleton prediction, skin-weight prediction, merge — via the upstream `launch/inference/*.sh` scripts. Turning off `return_mesh` only skips the final merge; the skeleton and skin stages still run because stage 2 depends on stage 1.
- **Input formats**: UniRig accepts OBJ, FBX, GLB, and VRM. Non-mesh inputs (point clouds, gaussian splats) are not supported — convert upstream with `model-3d-converter` first.
- **Reproducibility**: Fix `seed` to make the autoregressive skeleton sampler deterministic. Leaving `seed` unset uses UniRig's built-in default of `12345`.
- **Output**: The result carries whichever of `mesh` / `skeleton` / `skin` were requested. Any glTF-compatible viewer (`<model-viewer>`, Blender, three.js, Unity's glTFast) can load the resulting GLB and play back the rig with off-the-shelf motion clips. The FBX outputs are intermediate artefacts most useful for inspecting UniRig's per-stage predictions.
