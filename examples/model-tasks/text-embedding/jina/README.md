# Jina Embeddings Example

This example generates text embeddings locally with Jina AI's `jina-embeddings-v2-base-en`. The v2 base model uses a BERT backbone with ALiBi attention, supporting long inputs up to 8,192 tokens.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources for running embedding models (recommended: 4GB+ RAM)
- Internet connection for the initial model download
- The model ships custom modeling code, so `trust_remote_code` is enabled in `model-compose.yml`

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

- **Family**: Jina Embeddings
- **Repository**: [jinaai/jina-embeddings-v2-base-en](https://huggingface.co/jinaai/jina-embeddings-v2-base-en)
- **Output Dimensions**: 768
- **Max Sequence Length**: 8,192 tokens
- **Languages**: English (multilingual and code variants available)
- **License**: Apache 2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers representing the text embedding |

## Tips

Jina Embeddings v2 does not require instruction prefixes; queries and documents are embedded identically. The long 8K context window is useful for chunking fewer, larger passages in long-document retrieval.

## Troubleshooting

- **Download requires trust_remote_code**: This example already sets `trust_remote_code: true`.
- **Out of memory**: Switch to the smaller `jinaai/jina-embeddings-v2-small-en`.
- **Slow first request**: The initial model download (~550MB) and load can take a minute.
