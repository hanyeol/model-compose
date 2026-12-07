# Grounded Image Description Example (Kosmos-2)

This example produces grounded image descriptions that reference specific regions of the image using Microsoft's Kosmos-2, exposed through model-compose's built-in image-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run Kosmos-2 (recommended: 8GB+ RAM, GPU preferred)
- Internet connection for the initial model download (~6 GB)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   # Grounded caption (with inline bounding-box tags)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg" \
     -F "input[prompt]=<grounding>An image of"

   # Plain caption
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image
   - Optionally enter a Kosmos-2 prompt such as `<grounding>An image of`
   - Click "Run Workflow"

## Component Details

- **Model**: [microsoft/kosmos-2-patch14-224](https://huggingface.co/microsoft/kosmos-2-patch14-224)
- **Architecture**: `kosmos2` (multimodal LLM with region grounding; CLIP-style ViT-L/14 encoder + language decoder)
- **Parameters**: ~1.6B
- **Capabilities**: Grounded captioning, phrase grounding, referring expression generation, visual question answering
- **License**: MIT

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Input image file (JPEG, PNG, etc.) |
| `prompt` | text | No | Kosmos-2 prompt (e.g. `<grounding>An image of`); omit for plain captioning |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Kosmos-2 output; may contain inline `<phrase>` / `<object>` tags with normalized bounding boxes |

## Tips

- **Grounded output syntax**: With the `<grounding>` prefix, Kosmos-2 emits inline tags like `<phrase>a dog</phrase><object>...</object>` where `<object>` encodes region ids. Parse these downstream if you need boxes.
- **Describe a region**: Use the pattern `<grounding><phrase>the dog</phrase>` to prompt the model to describe or answer about that specific phrase.
- **Resolution**: This checkpoint uses patch14 at 224x224; very small subjects may be missed.
- **Comparison**: Unlike BLIP-2 or GIT, Kosmos-2 produces explicit spatial references, which makes it a good front-end for downstream detection/UI automation pipelines.

## Troubleshooting

- **No `<object>` tags appear**: You probably omitted the `<grounding>` prefix. Add it to the prompt to enable region output.
- **Slow first request**: Initial weight download (~6 GB) and load take several minutes; subsequent runs reuse the cache.
- **Out of memory**: Prefer GPU inference in float16, or fall back to a lighter model like BLIP-2 if region grounding is not required.
