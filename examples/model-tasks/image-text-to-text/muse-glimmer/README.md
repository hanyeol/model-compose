# Image-Text-to-Text Example (Muse-Glimmer 30B)

This example runs `meta-models/Muse-Glimmer-30B`, an OpenRouter-curated vision-language model, as a general-purpose multimodal assistant. It is exposed through model-compose's built-in image-text-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run a ~30B VLM: a multi-GPU node, a single high-memory accelerator (48GB+ VRAM), or a smaller GPU combined with quantization
- Internet connection for the initial model download

### Architecture Setting

The HuggingFace architecture enum in model-compose does not have a dedicated entry for Muse-Glimmer, so `architecture: auto` is used. The driver routes the repository through `AutoModelForImageTextToText`, which selects the appropriate processor and model classes from the repository's config.

### OpenRouter Curation

Muse-Glimmer is curated and published via OpenRouter's `meta-models` namespace. OpenRouter aggregates and routes to the upstream weights; using the HuggingFace driver pulls the hosted copy directly and runs it locally — no OpenRouter API key is needed for inference once the weights are on disk.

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
     -F "input[prompt]=Describe the scene and list any text visible in the image."
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image and enter a `prompt`
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "What is unusual about this picture?"}'
   ```

## Component Details

- **Model**: [meta-models/Muse-Glimmer-30B](https://huggingface.co/meta-models/Muse-Glimmer-30B)
- **Publisher**: `meta-models` (OpenRouter-curated collection)
- **Approximate Parameters**: ~30 billion
- **Architecture**: `auto` (routes through `AutoModelForImageTextToText`)
- **Capabilities**: General visual question answering, image captioning, chart and diagram reasoning, broad world knowledge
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

- **Hardware budgeting**: ~30B weights at float16 occupy roughly 60 GB. Fit on smaller hardware by enabling quantization (4-bit / 8-bit) on the component.
- **Deterministic answers**: `do_sample: false` keeps responses stable. Enable sampling with a temperature when you want more varied phrasing.
- **Prompt style**: Muse-Glimmer follows instruction-style prompts well; chain-of-thought style requests (e.g. `"Explain step by step what the diagram shows."`) tend to produce more detailed answers.
- **Smaller alternatives**: If you only need this behavior without 30B of weights, try Qwen2.5-VL-7B or Llava-Next-7B in the sibling examples.

## Troubleshooting

- **Out of memory on load**: Enable quantization (4-bit nf4 or 8-bit) through the HuggingFace driver, or move to a larger GPU / multi-GPU setup.
- **Slow first request**: Initial weight download is substantial for a 30B model; subsequent runs reuse the cache.
- **Truncated output**: Increase `max_output_length` (default is 512 here).
- **Unexpected responses**: Try a more specific prompt or enable sampling for variety.
