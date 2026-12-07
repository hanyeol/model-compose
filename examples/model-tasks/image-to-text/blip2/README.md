# Image Captioning Example (BLIP-2)

This example captions images and answers natural-language questions about them using Salesforce's BLIP-2 (OPT-2.7B), exposed through model-compose's built-in image-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run BLIP-2 (recommended: 12GB+ RAM, GPU strongly preferred)
- Internet connection for the initial model download (~15 GB in float32, ~8 GB in float16)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   # Pure captioning
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"

   # Zero-shot visual QA
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg" \
     -F "input[prompt]=Question: What is the person doing? Answer:"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image
   - Optionally enter a `prompt` phrased as `Question: ... Answer:` for VQA
   - Click "Run Workflow"

## Component Details

- **Model**: [Salesforce/blip2-opt-2.7b](https://huggingface.co/Salesforce/blip2-opt-2.7b)
- **Architecture**: `blip2` (frozen ViT-g vision encoder + Q-Former + frozen OPT-2.7B decoder)
- **Parameters**: ~3.7B total (2.7B frozen LLM + ~1B vision/Q-Former)
- **Capabilities**: Image captioning, zero-shot visual QA, instructed description
- **License**: MIT

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Input image file (JPEG, PNG, etc.) |
| `prompt` | text | No | Optional prompt; use `Question: ... Answer:` phrasing for VQA |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Caption or answer produced by BLIP-2 |

## Tips

- **Prompt phrasing**: For visual question answering, BLIP-2 was trained on the `Question: ... Answer:` template; freeform prompts often underperform.
- **Smaller variants**: `Salesforce/blip2-opt-2.7b-coco` is caption-tuned and gives tighter captions; `Salesforce/blip2-flan-t5-xl` swaps OPT for FLAN-T5 and follows instructions better.
- **Compared to BLIP-1**: BLIP-2 is roughly 10x larger than the base BLIP example but produces noticeably more detailed, context-aware descriptions.
- **VRAM**: Loading in float16 keeps the model under ~8 GB VRAM; prefer GPU inference for acceptable latency.

## Troubleshooting

- **Repetitive or empty answers**: Rephrase the prompt using the `Question: ... Answer:` template, or shorten the question.
- **Slow first request**: Initial weight download (~8-15 GB) and load can take several minutes; subsequent runs reuse the cache.
- **Out of memory**: Switch to `Salesforce/blip2-opt-2.7b` in float16 or run on CPU (expect multi-second latency).
