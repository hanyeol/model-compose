# Document OCR Example (LightOnOCR-2 1B)

This example performs document OCR by feeding a page image to LightOnAI's LightOnOCR-2 1B, a compact vision-language model tuned for faithful document transcription. It runs locally through model-compose's built-in image-text-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- Python environment with **`transformers >= 5.0`** (the LightOnOCR-2 processor/model classes are 5.0+ only)
- A GPU with 6GB+ VRAM is recommended; CPU works at reduced throughput
- Internet connection for the initial model download (~2 GB)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   # Transcribe a document image (default plain-text extraction)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png"

   # With a steering prompt — e.g. ask for Markdown layout preservation
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png" \
     -F "input[prompt]=Extract the text and preserve headings as Markdown."
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload a document page image (PNG, JPEG, or PDF-rasterized image)
   - Optionally enter a `prompt` to steer formatting
   - Click "Run Workflow"

## Component Details

- **Model**: [lightonai/LightOnOCR-2-1B](https://huggingface.co/lightonai/LightOnOCR-2-1B)
- **Architecture**: `lighton-ocr` (vision encoder + ~1B decoder, trained on multilingual document corpora)
- **Strengths**: Dense page layout, multi-column pages, mixed printed + handwritten text
- **Languages**: Multilingual (strong on Latin-script languages; also supports many non-Latin scripts — see the model card)
- **License**: Apache-2.0

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Document page image (PNG, JPEG, etc.) |
| `prompt` | text | No | Optional instruction to steer output formatting |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Transcribed text content of the page |

## Tips

- **Formatting prompts**: The model follows short instructions like `"Preserve tables as Markdown pipes"` or `"Output plain text without hyphenation."`
- **Multi-page documents**: Rasterize each PDF page separately and call the workflow once per page, then concatenate.
- **Non-Latin scripts**: Explicitly mentioning the script in the prompt (e.g. `"Output Korean Hangul characters, no romanization."`) improves faithfulness on mixed pages.

## Troubleshooting

- **`transformers` version error at load**: Upgrade to the 5.0 line — earlier releases do not expose the processor/model classes LightOnOCR-2 depends on.
- **Garbled or truncated output**: Raise `max_output_length` (the default in this example is 2048).
- **Out of memory**: Drop to CPU (`device: cpu`) or enable quantization on the component — 1B weights quantize cleanly to 8-bit.
