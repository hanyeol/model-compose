# Image-to-Video Model Task Example (Wan 2.2)

This example animates a still image into a short clip using **Wan 2.2**, the open-weights video diffusion model released by Wan-Video. Provide a first-frame image and a prompt describing the motion. It is exposed through model-compose's built-in image-to-video task.

## Overview

Wan 2.2 pairs a T5 text encoder with a DiT video backbone trained at 24 fps, and the image-to-video variant conditions the DiT on an input first frame. The example wires this up as a local, declarative workflow:

1. **Local Diffusion Pipeline**: Runs the upstream Wan-Video `wan.WanI2V` / `wan.WanTI2V` pipeline end-to-end — no external API.
2. **Preset-driven Checkpoints**: `preset: i2v-a14b` (14B) for higher fidelity; switch to `preset: ti2v-5b` (5B) for a lighter checkpoint that also accepts text conditioning.
3. **24 GB Recipe**: `cpu_offload: true` enables the Wan pipeline's combined DiT offload + T5-on-CPU + dtype conversion recipe, which is required to fit the 14B model on a 24 GB consumer board.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU. The 14B A14B preset needs 24 GB with `cpu_offload: true` (default in this example) or ~48 GB without offload. H100-class hardware runs comfortably without offload; a RTX 4090 (24 GB) needs offload enabled. H200 fits the full pipeline.
- Enough disk space for the checkpoint (~30-60 GB depending on preset, including DiT, T5 encoder, and VAE shards).
- A Python environment where `torch (>= 2.9, < 2.11)`, a matching `flash-attn==2.8.3.post1` wheel, `diffusers`, `transformers`, `accelerate`, `imageio`, `decord`, and `wan` (from the Wan-Video GitHub repo) can be installed — the driver installs these into `.venv/wan` on first run.
- A C/C++ toolchain to build `flash-attn` if no prebuilt wheel matches your platform.

### Model Access

Wan 2.2 weights live on Hugging Face at `Wan-AI/Wan2.2-I2V-A14B` (and `Wan-AI/Wan2.2-TI2V-5B` for the 5B preset) under the Apache-2.0 license — no gating. For faster downloads inside China, mirror the repo or point `model:` at a local path.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup downloads the checkpoint from Hugging Face. Expect a long initial setup; subsequent runs reuse the cached shards.

2. **Run the workflow:**
   ```bash
   # Minimal call — animate a still into a short clip.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"image": "https://example.com/first-frame.jpg", "prompt": "the camera slowly pushes in, leaves drifting across the frame"}}'

   # Pin the seed and request a longer clip.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"image": "@./still.png", "prompt": "waves crashing, slow-motion spray", "num_frames": 121, "seed": 42}}'
   ```

3. **Open the Web UI:**
   `http://localhost:8081` opens a Gradio form that drives the same workflow.

## Switching Presets

The example defaults to `preset: i2v-a14b`. To use the smaller text + image variant, update the component:

```yaml
component:
  # ...
  family: wan
  preset: ti2v-5b
  model:
    provider: huggingface
    repository: Wan-AI/Wan2.2-TI2V-5B
```

The 5B preset halves VRAM and time per clip at the cost of some fidelity, and accepts a `prompt` for dual text + image conditioning.

## Shutdown

```bash
model-compose down
```
