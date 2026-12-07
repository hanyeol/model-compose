# Image-Text-to-Text Example (Reka Edge)

This example runs Reka AI's `RekaAI/reka-edge-2603`, a vision-language model purpose-built for edge and mobile deployment, through model-compose's built-in image-text-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- A modern consumer GPU (6-12GB VRAM is usually enough); the model also runs on Apple Silicon and on CPU at reduced throughput
- Internet connection for the initial model download

### Trust Remote Code

Reka's edge VLM ships custom modeling code under its `auto_map` so the correct vision encoder, projector, and language-model classes are constructed. The compose file enables `trust_remote_code: true` under `model`. Only enable this for repositories you trust.

### Architecture Setting

The HuggingFace architecture enum in model-compose does not have a dedicated entry for Reka's edge VLM, so `architecture: auto` is used. The driver routes the repository through `AutoModelForImageTextToText`, which picks up the custom classes declared in the repository's config.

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
     -F "input[prompt]=Describe what you see and read any visible text."
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image and enter a `prompt`
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "What is in this picture?"}'
   ```

## Component Details

- **Model**: [RekaAI/reka-edge-2603](https://huggingface.co/RekaAI/reka-edge-2603)
- **Developer**: Reka AI
- **Target Deployment**: Edge and mobile devices — tuned for low-latency inference on constrained hardware
- **Architecture**: `auto` (routes through `AutoModelForImageTextToText`; custom classes declared via `auto_map`)
- **Capabilities**: Visual question answering, image captioning, lightweight on-device multimodal chat
- **License**: Refer to the model card on HuggingFace

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Input image (PNG, JPEG, etc.) |
| `prompt` | text | Yes | Instruction or question about the image |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Model response grounded in the image |

## Tips

- **Edge deployment**: Reka's edge VLM is tuned to run with modest memory and latency budgets, making it a good fit when you need multimodal reasoning on a laptop, kiosk, or mobile backend rather than a datacenter accelerator.
- **Quantization-friendly**: Because the model is already small, 8-bit quantization typically retains most of its quality — useful for even tighter VRAM budgets.
- **Prompt style**: Short, explicit prompts (`"List the objects on the table."`) tend to perform better than long, open-ended essays.
- **Scaling up**: If the edge checkpoint is too limited for your use case, consider a mid-size VLM such as Qwen2.5-VL-3B or LlaVA-Next-Mistral-7B in the sibling examples.

## Troubleshooting

- **`trust_remote_code` prompts / errors**: Ensure `trust_remote_code: true` is set on the `model` block in the compose file (already the case for this example).
- **Out of memory**: Lower image resolution before upload, enable 8-bit quantization, or drop to CPU.
- **Slow first request**: Initial weight download and custom-code load path take a short while on first startup; subsequent runs reuse the cache.
- **Truncated output**: Increase `max_output_length` (default is 512 here).
