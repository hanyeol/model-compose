# ModernBERT Text Embedding Example

This example generates text embeddings locally with Answer.AI's ModernBERT base model. ModernBERT is a modernized BERT architecture with rotary position embeddings, GeGLU activations, and an 8K context window, serving as a strong backbone for embedding and classification tasks.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources for running embedding models (recommended: 4GB+ RAM)
- Internet connection for the initial model download

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Machine learning is transforming technology"}}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your input parameters
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"text": "Machine learning is transforming technology"}'
   ```

## Component Details

- **Family**: ModernBERT (Answer.AI)
- **Repository**: [answerdotai/ModernBERT-base](https://huggingface.co/answerdotai/ModernBERT-base)
- **Output Dimensions**: 768
- **Max Sequence Length**: 8,192 tokens
- **Languages**: English
- **License**: Apache 2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers representing the text embedding |

## Tips

ModernBERT-base is a pretrained backbone, not a retrieval-finetuned embedding model. Mean-pooled outputs work for general semantic similarity, but for best retrieval quality consider a ModernBERT-based checkpoint fine-tuned for embeddings (several community variants exist on the Hub).

## Troubleshooting

- **Out of memory**: Reduce the input length or use `max_concurrent_count: 1` (already the default here).
- **Slow first request**: The initial model download (~550MB) and load can take a minute.
- **Retrieval quality lower than expected**: Switch to a fine-tuned ModernBERT embedding checkpoint for retrieval-specific workloads.
