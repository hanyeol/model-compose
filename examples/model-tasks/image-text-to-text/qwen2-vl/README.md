# Image-Text-to-Text Example (Qwen2-VL)

This example runs Alibaba's Qwen2-VL-2B-Instruct as a general-purpose vision-language assistant, exposed through model-compose's built-in image-text-to-text task.

> Qwen2-VL is the predecessor to Qwen2.5-VL. For the newer generation (better OCR, higher resolution handling, stronger reasoning), see the sibling `qwen25-vl/` example.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run Qwen2-VL-2B (recommended: 8GB+ RAM, GPU strongly preferred)
- Internet connection for the initial model download (~4.5 GB)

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
     -F "input[prompt]=Describe this image and list the visible objects."
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image and enter a `prompt`
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "What is happening in this scene?"}'
   ```

## Component Details

- **Model**: [Qwen/Qwen2-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct)
- **Architecture**: `qwen2-vl` (dynamic-resolution ViT + Qwen2 language decoder, 2B parameters)
- **Capabilities**: Multi-turn visual chat, visual QA, OCR, document understanding, chart reading
- **License**: Apache-2.0 (weights); check the HuggingFace page for the Qwen tiers and usage terms

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Input image (single image per call) |
| `prompt` | text | Yes | Instruction or question about the image |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Qwen2-VL's response |

## Tips

- **Higher capacity**: Swap the model to `Qwen/Qwen2-VL-7B-Instruct` for stronger reasoning and OCR on complex layouts (~16 GB VRAM).
- **Deterministic answers**: `do_sample: false` is set by default so repeated requests produce stable outputs; flip to `true` with a temperature to get varied responses.
- **Longer outputs**: Raise `max_output_length` when asking for structured answers (JSON, tables, long descriptions).
- **When to pick Qwen2.5-VL instead**: For OCR-heavy documents, very high-resolution images, or when you need video support, the newer generation is a drop-in upgrade.

## Troubleshooting

- **Slow first request**: Initial weight download (~4.5 GB) and load take a few minutes; subsequent runs reuse the cache.
- **Out of memory**: Fall back to the 2B checkpoint if you started with 7B, and ensure the GPU is used; CPU inference is viable but slow.
- **Incorrect OCR / small text missed**: Qwen2-VL downsamples very large images internally; crop the region of interest or upgrade to Qwen2.5-VL, which handles larger pixel budgets.
