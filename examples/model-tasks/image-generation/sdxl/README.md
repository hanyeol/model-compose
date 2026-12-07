# Image-Generation Example (Stable Diffusion XL)

This example generates a 1024x1024 image from a text prompt using Stability AI's Stable Diffusion XL base 1.0, exposed through model-compose's built-in image-generation task.

## Prerequisites

- model-compose installed and available in your PATH
- A GPU with at least 10GB VRAM is strongly recommended (SDXL at 1024x1024 in fp16)
- Internet connection for the initial model download (~7 GB)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   # Default 1024x1024 render
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A cinematic shot of a red fox in a snowy forest, golden hour"}}' \
     -o output.png

   # Reproducible render with a fixed seed and negative prompt
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A neon-lit street in Tokyo at night", "negative_prompt": "blurry, watermark, text", "seed": 42}}' \
     -o output.png
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter a `prompt`; optionally set `negative_prompt`, `seed`, or `guidance_scale`
   - Click "Run Workflow" to receive a `.png` file back

## Component Details

- **Model**: [stabilityai/stable-diffusion-xl-base-1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0)
- **Architecture**: SDXL (two-stage CLIP-L + OpenCLIP-G text encoders, UNet + VAE)
- **Native resolution**: 1024x1024 (also strong at 1152x896, 896x1152, 1216x832, 832x1216)
- **License**: CreativeML Open RAIL++-M
- **Parameters**: ~3.5B UNet + ~800M text encoders

### Input Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `prompt` | text | — | Positive prompt describing the image |
| `negative_prompt` | text | (none) | What to avoid in the image |
| `width` | integer | 1024 | Output image width in pixels |
| `height` | integer | 1024 | Output image height in pixels |
| `seed` | integer | (none) | Random seed for reproducibility |
| `inference_steps` | integer | 30 | Number of denoising steps |
| `guidance_scale` | number | 7.5 | Classifier-free guidance strength |

## Tips

- **Aspect ratios**: SDXL was trained on specific bucketed resolutions. Prefer 1024x1024, 1152x896, 896x1152, 1216x832, 832x1216 for best quality.
- **Negative prompts**: Use them sparingly and concretely (`"blurry, watermark, text"`) rather than piling on adjectives.
- **Steps vs quality**: 25-40 is the sweet spot for the base model; going above 50 rarely helps.
- **Refiner**: This example uses only the SDXL base. For the refiner stage, chain a second component targeting `stabilityai/stable-diffusion-xl-refiner-1.0`.

## Troubleshooting

- **Out of memory**: Lower `width`/`height` to 768, enable `cpu_offload: model` on the component, or move to a GPU with more VRAM.
- **Slow first request**: Initial weight download (~7 GB) and pipeline construction can take several minutes; subsequent runs reuse the cache.
- **Washed-out colors / plastic faces**: Lower `guidance_scale` to 5-6 and raise `inference_steps` to 40.
