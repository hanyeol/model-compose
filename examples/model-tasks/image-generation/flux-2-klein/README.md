# Image-Generation Example (FLUX.2 Klein)

This example generates images from text prompts using Black Forest Labs' FLUX.2 Klein (4B), the open-weight, more efficient sibling of FLUX.2-dev. It is exposed through model-compose's built-in image-generation task.

## Prerequisites

- model-compose installed and available in your PATH
- A GPU with at least 16GB VRAM is recommended (text encoder is CPU-offloaded)
- Internet connection for the initial model download (~9 GB)

> Unlike FLUX.2-dev, FLUX.2 Klein is openly licensed and does not require an `HF_TOKEN` to download. If your HuggingFace cache is already configured you can run this example as-is.

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A moody rainy street in Tokyo at night, neon reflections, 35mm film look"}}' \
     -o output.png
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter a `prompt`; optionally set `seed`, `guidance_scale`, or dimensions
   - Click "Run Workflow" to receive a `.png` file back

## Component Details

- **Model**: [black-forest-labs/FLUX.2-klein-4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B)
- **Architecture**: FLUX.2 Klein (rectified-flow transformer, ~4B parameters) + multi-layer text encoder
- **Native resolution**: 1024x1024; strong across 1:1, 4:3, 3:2, 16:9
- **License**: open-weight FLUX.2 community license (verify on the HuggingFace model page)
- **Recommended recipe**: 50 inference steps, guidance 4.0, max sequence length 512

### Input Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `prompt` | text | — | Positive prompt describing the image |
| `width` | integer | 1024 | Output image width in pixels |
| `height` | integer | 1024 | Output image height in pixels |
| `seed` | integer | (none) | Random seed for reproducibility |
| `inference_steps` | integer | 50 | Number of denoising steps |
| `guidance_scale` | number | 4.0 | Classifier-free guidance scale |

## Tips

- **VRAM planning**: At 4B parameters, Klein fits comfortably on a 16 GB card with text encoder offload. Removing `cpu_offload` reduces latency on 24 GB+ cards.
- **Larger / higher-quality variant**: For maximum fidelity, swap to the gated `flux-2/` sibling example (FLUX.2-dev).
- **Inpainting**: FLUX.2 Klein also supports inpainting through `method: inpaint`; see the image-generation action schema for the full set of parameters.
- **Prompt style**: Long, natural-language prompts outperform tag-style prompts.

## Troubleshooting

- **Model not found**: If HuggingFace Hub reports the repository is unavailable, verify you are logged in (`huggingface-cli login`) or that the model hasn't been renamed; check the current model ID on the Black Forest Labs page.
- **Out of memory**: Lower `width`/`height`, switch to `cpu_offload: model`, or add a quantization config for 4-bit/8-bit weights.
- **Slow first request**: Initial weight download (~9 GB) and pipeline construction take a few minutes on first startup; subsequent runs reuse the cache.
