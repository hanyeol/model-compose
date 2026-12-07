# LDSR Image Upscaling Model Task Example

This example demonstrates diffusion-based image upscaling using the LDSR (Latent Diffusion Super-Resolution) family in model-compose. Unlike single-pass upscalers, LDSR runs a denoising diffusion process in latent space.

## Overview

LDSR comes from the latent diffusion paper (Rombach et al., 2022) and is the super-resolution variant distributed through HuggingFace's `diffusers` library as `LDMSuperResolutionPipeline`. Positioning against the siblings in this folder:

1. **Richer textures than GAN/transformer upscalers** — fine detail appears naturally rather than being hallucinated or smeared
2. **Stochastic** — different seeds produce different outputs
3. **Slow** — tens of sampling steps per image; expect seconds on GPU and minutes on CPU
4. **Fixed 4x** — the public OpenImages checkpoint is 4x; no other scale is currently published

If latency matters, pick `real-esrgan` or `swinir`. Pick LDSR when quality matters more than speed.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Python environment with torch, diffusers, PIL (automatically managed)
- Internet access for the first run (model download, ~2 GB)
- CUDA GPU recommended; CPU works but each image takes minutes

### Model Weights

| File                                      | Size   | Source                                   |
|-------------------------------------------|--------|------------------------------------------|
| `CompVis/ldm-super-resolution-4x-openimages` | ~2 GB | Automatically downloaded from HuggingFace |

The checkpoint is cached under the standard HuggingFace cache directory.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   # Default (100 steps)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg"

   # Fewer steps (faster, slightly lower quality)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg" \
     -F "input={\"inference_steps\": 50}"
   ```

   **Using Web UI:** open http://localhost:8081, upload an image, optionally adjust `inference_steps` and `seed`, click "Run Workflow".

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/low-resolution-image.jpg", "inference_steps": 50}'
   ```

## Component Details

- **Architecture**: Latent diffusion U-Net + VAE decoder (`diffusers.LDMSuperResolutionPipeline`)
- **Scale**: 4x (fixed by the published checkpoint)
- **Input**: RGB image at any resolution the GPU can hold; output = `4 * input`
- **Determinism**: Set a `seed` for reproducibility; omit for a fresh sample each call

## Customization

### Fewer Steps for Faster Iteration

LDSR benefits from ~100 steps on the final run, but 25-50 is enough to preview:

```yaml
action:
  image: ${input.image as image}
  params:
    inference_steps: 25
```

### Stochastic Sampling

DDIM `eta` controls the amount of injected noise; 0.0 is deterministic, 1.0 is fully stochastic. Values in between give a soft stylistic variation:

```yaml
action:
  image: ${input.image as image}
  params:
    eta: 0.3
```

### Downsample First

The `downsample_method` parameter lets you pre-shrink the input before upscaling — useful when the input is already larger than the model's effective receptive field:

```yaml
action:
  image: ${input.image as image}
  params:
    downsample_method: bicubic
```

## Troubleshooting

1. **First run is very slow / appears to hang**: The checkpoint is ~2 GB and downloaded on first use. Subsequent runs load from the local HuggingFace cache.
2. **Out of memory on GPU**: Lower the input resolution (LDSR's VAE grows quadratically with it), or reduce `inference_steps` which also shrinks peak buffers
3. **Output changes every run even with the same input**: Set `seed` to a fixed integer for reproducibility
4. **CPU run is unbearably slow**: Switch to `real-esrgan` or `swinir` — LDSR's diffusion loop is not practical on CPU for anything beyond thumbnails
