# Image-Text-to-Text Example (Idefics3)

This example runs HuggingFace's Idefics3-8B-Llama3 as a vision-language assistant, exposed through model-compose's built-in image-text-to-text task. Idefics3 is built around a SigLIP vision encoder and the Llama-3 8B backbone and natively supports multi-image interleaved conversations.

## Prerequisites

- model-compose installed and available in your PATH
- A GPU with at least 20GB VRAM is recommended (float16 inference, ~16 GB weights plus activations)
- Internet connection for the initial model download (~16 GB)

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
     -F "input[prompt]=What is the subject doing, and what mood does the image convey?"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image and enter a `prompt`
   - Click "Run Workflow"

## Component Details

- **Model**: [HuggingFaceM4/Idefics3-8B-Llama3](https://huggingface.co/HuggingFaceM4/Idefics3-8B-Llama3)
- **Architecture**: `idefics3` (SigLIP vision encoder + Perceiver resampler + Llama-3 8B chat backbone, ~8B parameters)
- **Capabilities**: Interleaved multi-image chat, visual QA, OCR, chart / document understanding, scene description
- **License**: Apache-2.0 (Meta Llama 3 Community License also applies to the backbone — check the model card)

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Input image (single image per call in this example) |
| `prompt` | text | Yes | Instruction or question about the image |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Idefics3's response |

## Tips

- **Strengths**: Idefics3 is particularly strong at document understanding, chart reading, and interleaved reasoning where the task involves multiple images and surrounding text.
- **Multi-image inputs**: The image-text-to-text schema supports lists of images per prompt; extend the action to pass `image: [...]` for comparison-style queries.
- **Backbone alternative**: `HuggingFaceM4/Idefics2-8b` uses a lighter Mistral-7B backbone; switch to it if Llama-3 licensing is a concern or you want slightly lower VRAM.
- **Deterministic answers**: `do_sample: false` is the default for reproducible outputs; flip to `true` with a temperature for more variety.

## Troubleshooting

- **Slow first request**: Initial weight download (~16 GB) and load take several minutes; subsequent runs reuse the cache.
- **Out of memory**: Use the HuggingFace driver's quantization config to load in 4-bit, or switch to a smaller model such as `HuggingFaceM4/Idefics2-8b`.
- **Garbled multilingual output**: Idefics3 is strongest in English; for CJK-heavy input prefer Qwen2.5-VL or InternVL.
