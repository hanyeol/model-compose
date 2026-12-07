# Image-Generation Example (FLUX.1-dev)

This example generates high-fidelity images from text prompts using Black Forest Labs' FLUX.1-dev, exposed through model-compose's built-in image-generation task.

## Prerequisites

- model-compose installed and available in your PATH
- A GPU with at least 24GB VRAM is strongly recommended (text encoder is CPU-offloaded)
- A HuggingFace access token with access to `black-forest-labs/FLUX.1-dev`
- Internet connection for the initial model download (~23 GB)

### Gated Model: HuggingFace Access Token

**FLUX.1-dev is gated.** Before running this example:

1. Visit https://huggingface.co/black-forest-labs/FLUX.1-dev and accept the FLUX.1-dev non-commercial license.
2. Create a HuggingFace access token at https://huggingface.co/settings/tokens that has read access to gated models.
3. Export it in the shell that runs `model-compose`:
   ```bash
   export HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

Without a valid `HF_TOKEN`, the initial weight download will fail with a 401/403 from HuggingFace Hub.

## How to Run

1. Start the service:
   ```bash
   HF_TOKEN=hf_xxx model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A quiet library at dusk, warm amber lamplight, cinematic composition"}}' \
     -o output.png
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter a `prompt`; optionally set `seed`, `guidance_scale`, or dimensions
   - Click "Run Workflow" to receive a `.png` file back

## Component Details

- **Model**: [black-forest-labs/FLUX.1-dev](https://huggingface.co/black-forest-labs/FLUX.1-dev)
- **Architecture**: FLUX (rectified-flow transformer, 12B parameters) + T5-XXL + CLIP-L text encoders
- **Native resolution**: 1024x1024; also strong at 1:1, 4:3, 3:2, 16:9 up to ~1.5MP
- **License**: FLUX.1 [dev] Non-Commercial License
- **Recommended recipe**: 28 inference steps, guidance 3.5

### Input Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `prompt` | text | — | Positive prompt describing the image |
| `width` | integer | 1024 | Output image width in pixels |
| `height` | integer | 1024 | Output image height in pixels |
| `seed` | integer | (none) | Random seed for reproducibility |
| `inference_steps` | integer | 28 | Number of denoising steps |
| `guidance_scale` | number | 3.5 | FLUX distilled guidance scale |

## Tips

- **No negative prompt**: FLUX.1-dev is distilled and ignores negative prompts; describe what you want positively.
- **Fast variant**: Switch the model to `black-forest-labs/FLUX.1-schnell` (also gated) and lower `inference_steps` to 4 and `guidance_scale` to 0.0 for a near-instant draft.
- **VRAM planning**: With `cpu_offload: [text_encoder]` this fits on a single 24 GB card. Switch to `cpu_offload: model` to drop below 16 GB at some latency cost.
- **Prompt style**: FLUX's T5 encoder rewards long, natural-language prompts over tag-style prompts.

## Troubleshooting

- **HTTP 401/403 on model download**: `HF_TOKEN` is missing, invalid, or the license has not been accepted on HuggingFace.
- **Out of memory**: Lower `width`/`height`, switch to `cpu_offload: model`, or add a `quantization` config for 4-bit/8-bit weights.
- **Slow first request**: Initial weight download (~23 GB) and pipeline construction take several minutes on first startup; subsequent runs reuse the cache.
