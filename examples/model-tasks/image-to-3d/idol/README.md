# Image-to-3D Gaussian Splat Example (Idol)

This example demonstrates how to convert a single image into a 3D Gaussian Splat using **Idol** (by speridlabs), exposed through model-compose's built-in `image-to-3d` task.

## Overview

Idol produces a 3D Gaussian Splatting asset (`.ply`) from one 2D image. Compared to mesh-based image-to-3D models, the output is a cloud of oriented Gaussians that renders cleanly in browser-based viewers (SparkJS, SuperSplat, Three.js) and composes well into interactive scenes.

This workflow provides:

1. **Local single-image Gaussian splat generation**: The flow-matching DiT + octree + Gaussian decoder run end-to-end on one image — no external API.
2. **High Gaussian ceiling**: `num_gaussians` picks any count in `[32768, 1048576]` (rounded down to a multiple of 32). The 1M upper bound is useful for heavy foliage, hair, and soft silhouettes.
3. **Two input modes**: `synthetic` (renders / generated images; tight crop 1.2) and `real` (photos; wider crop 1.7). Pick one to match the subject.
4. **Bundled background removal**: BiRefNet is loaded as part of the pipeline, so cluttered backgrounds are stripped automatically before the flow model sees the image.
5. **Ungated encoder mirrors**: The upstream DINOv3 and FLUX.2 VAE encoders are gated on Hugging Face. The default configuration below wires them to community mirrors so an idle HF account can run the pipeline without the access request round-trip.
6. **Optional fast CUDA sampler**: Flipping `fast: true` swaps in a fused CUDA kernel path (`kernels==0.19.0` + Ampere+), bringing end-to-end inference under 2 s on consumer GPUs.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU is strongly recommended. The pipeline runs encoders in bfloat16 and the main stack in float32 / float16; CPU and MPS work but are slow.
- A Python environment where `torch>=2.5`, `transformers>=4.56`, `diffusers>=0.40`, `safetensors`, `tensordict`, `plyfile`, and `pillow` can be installed — the first run installs them automatically into the isolated `.venv/idol`.
- A HuggingFace token is **not** required if you keep the default mirror encoders (`bschooled/...`, `unsloth/FLUX.2-dev`). If you swap back to the gated upstream (`facebook/...`, `black-forest-labs/FLUX.2-dev`), you need an HF token with access to both repositories.

### License

Idol code is released under the **Apache 2.0 License**; the model weights carry the upstream speridlabs research license. Review the [upstream LICENSE](https://github.com/speridlabs/idol-sdk/blob/main/LICENSE) before commercial use.

### Why Gaussian Splats

Compared to mesh-based image-to-3D output:

- **Fast browser rendering**: Pure point-cloud rasterization — no triangle setup, no UV baking, no PBR shading pipeline.
- **High visual fidelity**: Captures soft silhouettes, hair, foliage, and transparent surfaces that triangle meshes struggle with.
- **Not a drop-in mesh replacement**: Game engines, DCC tools, and physics pipelines still require meshes. Use Idol for web viewers, AR/VR scenes, and visualization; use Pixal3D / AniGen / Hi3D when you need a GLB.

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/image-to-3d/idol
   ```

2. (Optional) If your HuggingFace account is rate-limited, set `HF_TOKEN`:
   ```bash
   export HF_TOKEN=hf_xxx
   ```

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup creates `.venv/idol`, installs the minimal dependency set, clones idol-sdk, and downloads ~3 GB of weights for the main model plus ~1.7 GB (DINOv3 ViT-H+) and ~165 MB (FLUX.2 VAE subfolder) for the two encoders. Expect several minutes before the controller reports ready; subsequent runs reuse the cached venv and artefacts.

2. **Run the workflow:**

   **Using API:**
   ```bash
   # Minimal call — generate a .ply splat with default settings
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/subject.webp" \
     -F 'input={"image": "@img"}' \
     -o output.ply

   # Reproducible sampling with a fixed seed
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/subject.webp" \
     -F 'input={"image": "@img", "seed": 42}' \
     -o output.ply

   # Photo input — use the wider "real" crop
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img", "mode": "real"}' \
     -o output.ply

   # Dense output for hair / foliage
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/subject.webp" \
     -F 'input={"image": "@img", "num_gaussians": 1048576}' \
     -o output.ply
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an `image` (subject on any background — BiRefNet handles the removal)
   - Optionally set `mode` (`synthetic` / `real`), `seed`, or `num_gaussians`
   - Click "Run Workflow" to receive the splat file back

3. **Visualize the result**: drop the `.ply` into [SparkJS](https://sparkjs.dev) or [SuperSplat](https://superspl.at/editor), or load it from a Three.js scene with `@mkkellogg/gaussian-splats-3d`.

## Configuration Reference

### Component Fields

| Field             | Description                                                                                                                                                 | Default              |
|-------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------|
| `task`            | Must be `image-to-3d`.                                                                                                                                      | —                    |
| `driver`          | Must be `custom`.                                                                                                                                           | —                    |
| `family`          | Must be `idol`.                                                                                                                                             | —                    |
| `model`           | Idol model repository (HuggingFace repo or local path).                                                                                                     | `speridlabs/idol`    |
| `device`          | Compute device. `cuda` recommended; `mps` / `cpu` work without `fast`.                                                                                      | `auto`               |
| `image_encoder`   | Overrides the image-conditioning encoder (currently DINOv3 ViT-H+/16). Standard submodule config — set `precision` here (`bfloat16` / `float16` / `float32`) to control the encoder dtype. | upstream (gated)     |
| `vae`             | Overrides the latent VAE (currently FLUX.2 VAE). Standard submodule config.                                                                                 | upstream (gated)     |
| `optimize`        | Enable CUDA-only sampling optimizations (torch.compile, batched CFG, TF32, cuDNN SDPA).                                                                     | `true`               |
| `fast`            | Use the fused CUDA fast sampler. Requires `kernels==0.19.0` and Ampere+ (sm_80+).                                                                           | `false`              |

### Action Fields

| Field                 | Description                                                                              | Default      |
|-----------------------|------------------------------------------------------------------------------------------|--------------|
| `image`               | Input image (single, list, or stream).                                                   | —            |
| `seed`                | Random seed for reproducible sampling.                                                   | `42`         |
| `batch_size`          | Number of inputs processed per batch when the input is a list or stream.                 | `1`          |
| `params.mode`         | Input kind: `synthetic` (crop 1.2) or `real` (crop 1.7).                                 | `synthetic`  |
| `params.steps`        | Flow-matching sampler steps.                                                             | `50`         |
| `params.cfg_strength` | Classifier-free guidance strength. `<= 1.0` disables CFG.                                | `3.0`        |
| `params.rescale_t`    | Flow-matching timestep schedule shift. `1.0` is uniform; higher weights early steps.     | `3.0`        |
| `params.num_gaussians`| Target Gaussian count in `[32768, 1048576]`, rounded down to a multiple of 32.           | `262144`     |
| `params.crop_margin`  | Crop margin override around the preprocessed subject; overrides the `mode` default.      | (from mode)  |

## Notes

- **Two gated encoders**: Idol depends on `facebook/dinov3-vith16plus-pretrain-lvd1689m` (image encoder) and `black-forest-labs/FLUX.2-dev` (VAE) by default. Both require accepting terms on Hugging Face before download. The bundled config swaps them via the role-based `image_encoder` / `vae` fields for `bschooled/dinov3-vith16plus-pretrain-lvd1689m` and `unsloth/FLUX.2-dev`, both ungated and byte-identical to the upstream weights for the encoder portions.
- **FLUX.2 VAE subset download**: `unsloth/FLUX.2-dev` hosts the full 32B DiT alongside the VAE. The `allow_patterns: ["vae/*"]` filter keeps the download to ~165 MB — the FLUX.2 VAE weights are the only part Idol needs.
- **Pip package via GitHub**: idol-sdk is a proper installable package but is not published on PyPI. The driver installs it from `speridlabs/idol-sdk@main` on first setup.
- **Isolated runtime**: The model worker runs in `.venv/idol` so idol's torch build does not clash with the controller's site-packages.
- **Device support**: CUDA / MPS / CPU all work for base sampling; MPS and CPU ignore `optimize` (no torch.compile / TF32). The `fast` sampler is CUDA Ampere+ only — it raises on load if the resolved device is not `cuda`.
- **Gaussian count granularity**: `num_gaussians` is rounded down to the nearest multiple of 32 (anchor-point granularity). Idol prints the actual count used.
- **Output**: The result is a single `.ply` file per input (or a list for batched inputs). No `.splat` export — use SuperSplat to convert if needed.
