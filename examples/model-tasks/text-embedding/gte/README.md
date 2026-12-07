# GTE Text Embedding Example

This example generates text embeddings locally with Alibaba DAMO Academy's GTE (General Text Embeddings) model. GTE is trained on a diverse mix of text pairs and performs well on retrieval, clustering, and semantic similarity tasks.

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

- **Family**: GTE (General Text Embeddings)
- **Repository**: [thenlper/gte-base](https://huggingface.co/thenlper/gte-base)
- **Output Dimensions**: 768
- **Max Sequence Length**: 512 tokens
- **Languages**: English (multilingual variants available)
- **License**: MIT

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers representing the text embedding |

## Tips

GTE does not require instruction prefixes; queries and documents are embedded the same way. For asymmetric retrieval use cases, cosine similarity on the normalized embeddings works well out of the box. Smaller (`gte-small`) and larger (`gte-large`) checkpoints are available if you need to trade off quality against latency.

## Troubleshooting

- **Out of memory**: Switch to `thenlper/gte-small` for a lighter footprint.
- **Slow first request**: The initial model download (~430MB) and load can take a minute; subsequent runs reuse the cache.
- **Low similarity scores**: Make sure embeddings are normalized before computing cosine similarity.
