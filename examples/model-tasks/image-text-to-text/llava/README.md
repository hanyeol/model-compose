# Image-Text-to-Text Example (LLaVA 1.5)

This example runs the open-source LLaVA-1.5-7B vision-language assistant, exposed through model-compose's built-in image-text-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- A GPU with at least 16GB VRAM is recommended (float16 inference)
- Internet connection for the initial model download (~14 GB)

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
     -F "input[prompt]=What is unusual about this picture?"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image and enter a `prompt`
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "Describe the setting in two sentences."}'
   ```

## Component Details

- **Model**: [llava-hf/llava-1.5-7b-hf](https://huggingface.co/llava-hf/llava-1.5-7b-hf)
- **Architecture**: `llava` (CLIP ViT-L/14 vision encoder + 2-layer MLP projector + Vicuna-7B / Llama-2 chat backbone, ~7B parameters)
- **Capabilities**: Visual chat, VQA, scene description, general multimodal instruction following
- **License**: Llama 2 Community License (check the HuggingFace page for the full terms)

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Input image |
| `prompt` | text | Yes | Instruction or question about the image |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | LLaVA's response |

## Tips

- **Prompt style**: LLaVA-1.5 was instruction-tuned on a mixture of visual-instruction data; short natural-language prompts work well. The driver wraps your prompt in the model's chat template automatically.
- **Higher-resolution images**: LLaVA-1.5 uses a fixed 336-pixel image side. For large/complex layouts or OCR, the sibling `llava-next/` example lifts that limit via tiling.
- **Larger backbone**: Switch the model to `llava-hf/llava-1.5-13b-hf` (~26 GB) for noticeably better reasoning, if you have the VRAM.
- **Deterministic vs. creative**: `do_sample: false` keeps answers stable; enable sampling with a temperature for more varied output.

## Troubleshooting

- **Slow first request**: Initial weight download (~14 GB) and load take several minutes; subsequent runs reuse the cache.
- **Out of memory**: Switch to 4-bit/8-bit quantization through the HuggingFace driver's quantization config, or move to the smaller `llava-hf/bakLlava-v1-hf` as a lighter alternative.
- **OCR / dense text misses**: LLaVA-1.5 downsamples to 336x336; prefer LLaVA-NeXT or Qwen2-VL for OCR-heavy inputs.
