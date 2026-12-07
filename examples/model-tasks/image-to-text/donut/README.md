# Document VQA Example (Donut)

This example answers natural-language questions about a document image using NAVER Clova's Donut (Document Understanding Transformer) fine-tuned on DocVQA, exposed through model-compose's built-in image-to-text task.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run Donut (recommended: 6GB+ RAM, GPU optional)
- Internet connection for the initial model download (~800 MB)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/invoice.png" \
     -F "input[question]=What is the total amount due?"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload a document image (invoice, receipt, form, etc.)
   - Enter a `question` about the document
   - Click "Run Workflow"

## Component Details

- **Model**: [naver-clova-ix/donut-base-finetuned-docvqa](https://huggingface.co/naver-clova-ix/donut-base-finetuned-docvqa)
- **Architecture**: `donut` (OCR-free vision-encoder + BART-style decoder, ~200M parameters)
- **Approach**: Reads the document end-to-end without a separate OCR step; the decoder produces structured answers directly
- **Fine-tuning**: DocVQA (SP-DocVQA benchmark)
- **License**: MIT

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Document page image (JPEG, PNG, etc.) |
| `question` | text | Yes | Natural-language question about the document |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Donut's answer to the question |

## Tips

- **Phrase questions precisely**: Donut-DocVQA was trained on short, factoid-style questions (`"What is the invoice date?"`, `"Who is the recipient?"`), not open-ended ones.
- **Answer scope**: The model returns a span-style answer; expect short strings (dates, totals, names), not sentences.
- **Image quality**: Donut is OCR-free, so scan resolution and contrast matter. Aim for at least 150 DPI equivalent for printed documents.
- **Other Donut variants**:
  - `naver-clova-ix/donut-base-finetuned-cord-v2` — receipts (CORD benchmark)
  - `naver-clova-ix/donut-base-finetuned-rvlcdip` — document type classification

## Troubleshooting

- **Nonsense or empty answers**: The question may be out of distribution for DocVQA; rephrase as a short factoid, or use a different Donut fine-tune for your domain.
- **Slow first request**: Initial model download (~800 MB) and load can take a minute; subsequent runs reuse the cache.
- **Low accuracy on handwritten pages**: Donut was trained mostly on printed documents; consider a larger multimodal model for handwritten / mixed inputs.
