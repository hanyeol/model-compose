# Video-to-Video Model Task Example (Wan 2.2 Animate)

This example retargets the motion of a driving video onto a reference character using **Wan 2.2 Animate** (preset `animate-14b`). Supply a driving clip as the motion source and a reference image as the target character; the pipeline extracts 2D pose and body boxes from the driving clip, then synthesizes a new video of the reference character following the extracted motion. It is exposed through model-compose's built-in video-to-video task.

## Overview

Wan-Animate combines three stages into one declarative component:

1. **Pose extraction (preprocessing)**: A YOLOv10 person detector locates body boxes per frame, and ViTPose-H whole-body predicts 2D keypoints. These are the required auxiliary checkpoints — pose retargeting cannot run without them.
2. **Optional pose retargeting / replacement**: With `retarget_flag: true`, the driving skeleton is adapted to the reference character's proportions. With `replace_flag: true`, SAM2 segments the driving subject so the DiT generator replaces it with the reference character (requires the `sam2_model` field). `use_flux: true` additionally invokes FLUX.1-Kontext for pose editing (requires `flux_kontext_model`).
3. **Diffusion generation**: The Wan 2.2 Animate DiT (14B) synthesizes 77-frame clips (4n+1 constraint); the driver chains clips to cover the driving video's length.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU. The 14B Animate preset needs 24 GB with `cpu_offload: true` (default in this example) or ~48 GB without offload. H100 / H200-class hardware runs comfortably without offload; a RTX 4090 (24 GB) needs offload enabled.
- Enough disk space for the base checkpoint (~40-50 GB including DiT, T5 encoder, VAE, and the `process_checkpoint/` folder with the pose/det ONNX files), plus ~2.5 GB for `sam2_hiera_large.pt` if you enable replacement, plus ~24 GB for FLUX.1-Kontext-dev if you enable pose editing.
- A Python environment where `torch (>= 2.9, < 2.11)`, a matching `flash-attn==2.8.3.post1` wheel, `diffusers`, `transformers`, `accelerate`, `opencv-python`, `imageio`, `decord`, and `wan` (from the Wan-Video GitHub repo) can be installed — the driver installs these into `.venv/wan` on first run.

### Model Access

Wan 2.2 Animate weights live on Hugging Face at `Wan-AI/Wan2.2-Animate-14B` under the Apache-2.0 license — no gating. The pose and detection ONNX files are shipped inside that same repo (under `process_checkpoint/`); the YAML uses `filename:` to pick each one. If you enable FLUX-based pose editing, `black-forest-labs/FLUX.1-Kontext-dev` is gated — accept its license and run `hf auth login` (or export `HF_TOKEN`) first.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup downloads the base checkpoint and the two preprocessing ONNX files. Expect a long initial setup; subsequent runs reuse the cached shards.

2. **Run the workflow:**
   ```bash
   # Minimal call — retarget a dance clip onto a character portrait.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"video": "https://example.com/dance.mp4", "reference_image": "https://example.com/character.png"}}'

   # Enable character replacement (requires `sam2_model` uncommented in the YAML).
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"video": "@./driving.mp4", "reference_image": "@./target.png", "replace_flag": true, "seed": 42}}'
   ```

3. **Open the Web UI:**
   `http://localhost:8081` opens a Gradio form that drives the same workflow.

## Shutdown

```bash
model-compose down
```
