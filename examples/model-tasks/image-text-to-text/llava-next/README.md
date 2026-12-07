# Image-Text-to-Text Example (LLaVA-NeXT / v1.6)

This example runs LLaVA-NeXT (v1.6) with the Mistral-7B backbone, exposed through model-compose's built-in image-text-to-text task. Compared to LLaVA-1.5, NeXT tiles the input to accept higher-resolution images and performs noticeably better on OCR, charts, and dense scenes.

## Prerequisites

- model-compose installed and available in your PATH
- A GPU with at least 16GB VRAM is recommended (float16 inference)
- Internet connection for the initial model download (~15 GB)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/document.png" \
     -F "input[prompt]=Summarize the key points of this document."
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image and enter a `prompt`
   - Click "Run Workflow"

## Component Details

- **Model**: [llava-hf/llava-v1.6-mistral-7b-hf](https://huggingface.co/llava-hf/llava-v1.6-mistral-7b-hf)
- **Architecture**: `llava-next` (CLIP ViT vision encoder with multi-crop tiling + Mistral-7B chat backbone, ~7B parameters)
- **Capabilities**: Visual chat, VQA, OCR, document / chart / infographic understanding, dense-scene description
- **License**: Apache-2.0 for the Mistral backbone + the LLaVA fine-tune terms (see the HuggingFace page)

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Input image (single image per call) |
| `prompt` | text | Yes | Instruction or question about the image |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | LLaVA-NeXT's response |

## Tips

- **High-resolution handling**: LLaVA-NeXT crops the input into multiple tiles plus a global view, so wide screenshots and detailed documents retain more fine information than with LLaVA-1.5.
- **Backbone choice**:
  - `llava-hf/llava-v1.6-mistral-7b-hf` — balanced, strong English default (this example)
  - `llava-hf/llava-v1.6-vicuna-7b-hf` — Vicuna 7B backbone
  - `llava-hf/llama3-llava-next-8b-hf` — Llama-3 8B backbone, stronger reasoning
  - `llava-hf/llava-v1.6-34b-hf` — Yi 34B backbone, highest quality but ~70 GB VRAM in fp16
- **Deterministic answers**: `do_sample: false` keeps answers stable; flip to `true` with a temperature for more variety.
- **When to pick Qwen2-VL / Qwen2.5-VL instead**: Those models handle video and multi-image chats natively; LLaVA-NeXT is single-image.

## Troubleshooting

- **Slow first request**: Initial weight download (~15 GB) and load take several minutes; subsequent runs reuse the cache.
- **Out of memory**: Load in 4-bit via the HuggingFace driver's quantization config, or downgrade to `llava-hf/llava-v1.6-mistral-7b-hf` if you were trying the 34B variant.
- **Still missing small text**: Tiling helps but is not unlimited. Crop the region of interest or use a layout-aware OCR model upstream.
