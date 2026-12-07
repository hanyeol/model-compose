# Screenshot-to-Text Example (Pix2Struct)

This example parses screenshots, charts, and UI into structured text using Google's Pix2Struct, exposed through model-compose's built-in image-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run Pix2Struct base (recommended: 6GB+ RAM, GPU optional)
- Internet connection for the initial model download (~1.1 GB)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/screenshot.png"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload a screenshot, chart, or UI image
   - Optionally enter a short `prompt` (Pix2Struct renders it onto the image as a header)
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/screenshot.png"}'
   ```

## Component Details

- **Model**: [google/pix2struct-base](https://huggingface.co/google/pix2struct-base)
- **Architecture**: `pix2struct` (ViT encoder + T5-style decoder trained on screenshot-to-HTML)
- **Parameters**: ~282M
- **Approach**: Reads an image directly (no OCR) and emits structured text; the prompt is rendered as a header on the image, which the model then "reads"
- **License**: Apache-2.0

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Screenshot, chart, or UI image |
| `prompt` | text | No | Optional task header (`"Answer the following question: ..."`) rendered onto the image |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Structured text produced by Pix2Struct |

## Tips

- **Choose a task-specific checkpoint**: The base checkpoint is a general pretrain. For practical use, pick a fine-tune:
  - `google/pix2struct-chartqa-base` — chart question answering
  - `google/pix2struct-docvqa-base` — document VQA
  - `google/pix2struct-infographics-vqa-base` — infographic VQA
  - `google/pix2struct-screen2words-base` — screenshot summarization
- **Header prompt**: Unlike most VLMs, Pix2Struct consumes the prompt by painting it onto the image header. Keep prompts short and task-shaped.
- **Image aspect ratio**: Tall screenshots (web pages, chat logs) are handled natively; no need to tile.

## Troubleshooting

- **Empty / HTML-style output on real tasks**: You're probably still on `pix2struct-base`; switch to a task-specific fine-tune.
- **Slow first request**: Initial weight download (~1.1 GB) and load take about a minute; subsequent runs reuse the cache.
- **Garbled text on photos**: Pix2Struct was pretrained on rendered pages — it underperforms on natural photographs. Use BLIP-2 or GIT for scene captions.
