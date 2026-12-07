# Image-Generation Example (Hunyuan-Image)

This example generates images from text prompts using Tencent's Hunyuan diffusion transformer, exposed through model-compose's built-in image-generation task with the `hunyuan-image` architecture.

## Prerequisites

- model-compose installed and available in your PATH
- A CUDA-capable GPU with 16GB+ VRAM recommended at 1024x1024 bfloat16
- Internet connection for the initial model download

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   # English prompt
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A jade dragon coiled around a pagoda, ink-wash style"}}' \
     -o output.png

   # Chinese prompt — Hunyuan excels at zh prompts
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "一只在竹林中休息的熊猫,水墨画风格,留白构图"}}' \
     -o output.png
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter a `prompt` in English or Chinese; optionally set `seed`, `negative_prompt`, or dimensions
   - Click "Run Workflow" to receive a `.png` file back

## Component Details

- **Model**: [tencent/HunyuanDiT](https://huggingface.co/tencent/HunyuanDiT)
- **Architecture**: `hunyuan-image` (Hunyuan diffusion transformer with multilingual text encoders)
- **Native resolution**: 1024x1024 (bucketed support for 16:9, 9:16, 4:3, 3:4)
- **License**: Tencent Hunyuan Community License (check the model card for commercial use terms)
- **Strengths**: Strong bilingual (Chinese + English) prompt handling, calligraphic / ink-wash aesthetics

### Input Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `prompt` | text | — | Positive prompt (English or Chinese) |
| `negative_prompt` | text | (none) | What to avoid in the image |
| `width` | integer | 1024 | Output image width in pixels |
| `height` | integer | 1024 | Output image height in pixels |
| `seed` | integer | (none) | Random seed for reproducibility |
| `inference_steps` | integer | 50 | Number of denoising steps |
| `distilled_guidance_scale` | number | 3.25 | Hunyuan's adaptive projected-mix guidance scale |

## Tips

- **Multilingual prompts**: Hunyuan is trained with bilingual text encoders — Chinese prompts often produce more culturally-grounded results than translated English prompts.
- **Steps**: 40-60 is the quality sweet spot; going above 70 rarely helps.
- **Model variants**: Set the `model` field to a specific Hunyuan-Image release (e.g. `tencent/HunyuanImage-2.1`) to try the newer two-stage checkpoints with higher-resolution outputs.

## Troubleshooting

- **Pipeline not found**: Make sure your `diffusers` install provides `HunyuanImagePipeline`. On older `diffusers` versions, upgrade the package.
- **Out of memory**: Add `cpu_offload: model` to the component, drop `width`/`height` to 768, or lower `inference_steps`.
- **Slow first request**: Initial weight download and pipeline construction take several minutes on first startup; subsequent runs reuse the cache.
