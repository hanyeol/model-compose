# Image-Text-to-Text Example (InternVL)

This example runs OpenGVLab's InternVL2-2B as a compact bilingual vision-language assistant, exposed through model-compose's built-in image-text-to-text task. InternVL is particularly strong on Chinese-English mixed inputs, OCR, and chart understanding.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run InternVL2-2B (recommended: 8GB+ RAM, GPU preferred)
- Internet connection for the initial model download (~4.5 GB)

### Trust Remote Code

InternVL2 repositories ship custom modeling code (vision-text fusion, chunked attention, etc.) that must be executed to construct the pipeline. The compose file enables `trust_remote_code: true` under `model`. Only enable this for repositories you trust.

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg" \
     -F "input[prompt]=请描述这张图片并指出其中的文字内容。"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image and enter a `prompt` (English or Chinese works well)
   - Click "Run Workflow"

## Component Details

- **Model**: [OpenGVLab/InternVL2-2B](https://huggingface.co/OpenGVLab/InternVL2-2B)
- **Architecture**: `internvl` (InternViT-300M-448px vision encoder + MLP projector + InternLM2-chat-1.8B backbone, ~2B parameters)
- **Capabilities**: Bilingual (Chinese + English) visual chat, document understanding, chart reading, OCR
- **License**: MIT for the model weights; verify the model card for backbone-specific terms

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Input image |
| `prompt` | text | Yes | Instruction or question (Chinese, English, or mixed) |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | InternVL's response |

## Tips

- **Scaling up**: Larger checkpoints in the same family — `OpenGVLab/InternVL2-8B`, `OpenGVLab/InternVL2-26B`, `OpenGVLab/InternVL2-Llama3-76B` — offer stronger reasoning at correspondingly higher VRAM budgets.
- **High-resolution images**: InternVL2 uses dynamic tiling (up to 12 tiles by default); detailed documents and infographics keep more fine information than with LLaVA-1.5.
- **Deterministic answers**: `do_sample: false` keeps responses stable; enable sampling with a temperature when you want variety.
- **When to pick Qwen2.5-VL instead**: Both handle Chinese well; Qwen2.5-VL ships without `trust_remote_code` and also supports video.

## Troubleshooting

- **`trust_remote_code` prompts / errors**: Ensure `trust_remote_code: true` is set on the `model` block in the compose file (already the case for this example).
- **Slow first request**: Initial weight download (~4.5 GB) and the custom-code load path take a few minutes on first startup; subsequent runs reuse the cache.
- **Out of memory**: Load in 4-bit via the HuggingFace driver's quantization config, or stay on the 2B checkpoint.
