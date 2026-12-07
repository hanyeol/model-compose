# Document OCR Example (GLM-OCR)

This example performs document OCR by feeding a page image to Zhipu AI's GLM-OCR, a vision-language model specialized for faithful document transcription. It runs locally through model-compose's built-in image-text-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run GLM-OCR (recommended: GPU with 12GB+ VRAM; CPU works at reduced throughput)
- Internet connection for the initial model download

### Trust Remote Code

GLM-OCR ships custom modeling code under its own `auto_map` so that the processor and model classes required for OCR inference are constructed correctly. The compose file enables `trust_remote_code: true` under `model`. Only enable this for repositories you trust.

### Architecture Setting

The HuggingFace architecture enum in model-compose does not have a dedicated entry for GLM-OCR, so `architecture: auto` is used. The driver routes the repository through `AutoModelForImageTextToText`, which picks up the custom classes declared in the repository's config.

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   # Default transcription — the model extracts page text
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png" \
     -F "input[prompt]=Transcribe the document content."

   # Ask for Markdown-structured output
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png" \
     -F "input[prompt]=Extract the text and preserve headings and tables as Markdown."
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload a document page image (PNG, JPEG, or PDF-rasterized image)
   - Enter a `prompt` to steer formatting
   - Click "Run Workflow"

## Component Details

- **Model**: [zai-org/GLM-OCR](https://huggingface.co/zai-org/GLM-OCR)
- **Developer**: Zhipu AI (`zai-org`)
- **Architecture**: `auto` (routes through `AutoModelForImageTextToText`)
- **Specialization**: Document OCR — plain-text transcription, layout-preserving extraction, table and formula recognition
- **Languages**: Strong bilingual (Chinese + English) coverage; also handles mixed layouts and dense pages
- **License**: Refer to the model card on HuggingFace for the latest license terms

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Document page image (PNG, JPEG, etc.) |
| `prompt` | text | Yes | Instruction such as "Transcribe the document content." or a format-steering request |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Transcribed text content of the page |

## Tips

- **Formatting prompts**: GLM-OCR responds well to short instructions like `"Preserve tables as Markdown pipes"`, `"Output LaTeX for math formulas"`, or `"Return plain text with no hyphenation"`.
- **Chinese documents**: GLM-OCR is particularly strong on CJK pages; you can ask directly in Chinese (e.g. `"请转写文档内容，并保留标题层级。"`).
- **Multi-page documents**: Rasterize each PDF page separately and call the workflow once per page, then concatenate.
- **Deterministic answers**: `do_sample: false` keeps transcriptions reproducible; enable sampling only when you want paraphrased output.

## Troubleshooting

- **`trust_remote_code` prompts / errors**: Ensure `trust_remote_code: true` is set on the `model` block in the compose file (already the case for this example).
- **Garbled or truncated output**: Raise `max_output_length` (default here is 2048; full A4 pages may need more).
- **Out of memory**: Switch to a smaller input resolution, drop to `device: cpu`, or enable quantization on the component.
- **Slow first request**: The initial weight download and custom-code load path take a few minutes on first startup; subsequent runs reuse the cache.
