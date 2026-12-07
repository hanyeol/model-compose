# Video-to-Video Model Task Example (MiniMax-H3 ref2va)

This example composes a short clip with native stereo audio from a text prompt plus reference images, reference audio, and an optional driving video using the **MiniMax-H3** Omni-Transformer's ref2va (reference-to-video+audio) workflow. The prompt references each attachment via `<Picture N>`, `<Audio N>`, and `<Video N>` labels in the order they are listed. It is exposed through model-compose's built-in video-to-video task.

## Overview

MiniMax-H3 ref2va packs the text condition, every reference image, every reference audio clip, and any supplied driving videos into one sequence and runs full self-attention over that sequence to produce **joint video + audio** in a single pipeline call. The example wires this up as a local, declarative workflow:

1. **Local Diffusion Pipeline**: Runs the HuggingFace diffusers `MiniMaxH3ModularPipeline` (ref2va workflow) end-to-end — no external API.
2. **Flexible References**: Upstream caps are up to 3 videos, 9 reference images, and 3 reference audio clips per call; the driver validates static-list sizes at config load. At least one of driving video, reference image, or reference audio must be present.
3. **Joint Video + Audio**: Each generation returns a 24 fps video track and a 32 kHz stereo audio track; both are muxed into a single mp4.
4. **Optional Sol-Attn Acceleration**: On NVIDIA Blackwell consumer GPUs (SM120), opting in to `sol_attn` routes the main transformer blocks through Sol-Attn's compiled `flex_attention` kernel, which is faster than SDPA on long packed sequences while keeping the trailing denoising steps dense for quality.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU. The Omni-Transformer is ~33B parameters — a single consumer GPU needs `cpu_offload: true` (set in the example) to fit. H100-class hardware can run without offload.
- Enough disk space for the checkpoint (~70 GB across the base transformer, Qwen3-VL text encoder, VAE, and audio VAE).
- A Python environment where `torch`, `diffusers (>= 0.36)`, `transformers (>= 4.45)`, and `av` can be installed — the first run installs them automatically.
- (Optional) To use Sol-Attn, an NVIDIA Blackwell consumer GPU reporting compute capability 12.0 (RTX 5090 / RTX PRO 6000). The example auto-installs the `mindor-sol-attn-blackwell` kernel package when `sol_attn` is enabled; other GPUs are routed to dense attention transparently.

### Model Access

MiniMax-H3 weights live on Hugging Face at `MiniMaxAI/MiniMax-H3` and are gated by the MiniMax H3 Community License. Accept the license on the model's Hugging Face page and run `hf auth login` (or export `HF_TOKEN`) before starting the service.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup downloads the checkpoint from Hugging Face (~70 GB). Expect a long initial setup; subsequent runs reuse the cached shards.

2. **Run the workflow:**
   ```bash
   # Prompt + single reference image + single reference audio, no driving video.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "The character in <Picture 1> speaks the line in <Audio 1> under warm neon.", "reference_image": "https://example.com/char.png", "reference_audio": "https://example.com/line.wav"}}'

   # Prompt + driving video + reference image for motion-conditioned ref2va.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "The subject in <Picture 1> performs the motion in <Video 1>.", "video": "@./driving.mp4", "reference_image": "@./target.png", "seed": 42}}'
   ```

3. **Open the Web UI:**
   `http://localhost:8081` opens a Gradio form that drives the same workflow.

## Switching the Attention Backend

To use Sol-Attn on a supported Blackwell host, set the backend on the component:

```yaml
component:
  # ...
  family: minimax-h3
  backend: sol
```

Optional Sol-Attn tuning lives under `action.params.sol_attn`. On non-SM120 hardware the processor logs a warning and falls back to dense attention on each attention call — no code change needed to run portably.

## Shutdown

```bash
model-compose down
```
