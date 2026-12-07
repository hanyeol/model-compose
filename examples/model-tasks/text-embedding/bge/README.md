# BGE Text Embedding Example

This example generates text embeddings locally with BAAI's BGE (BAAI General Embedding) model. BGE embeddings are optimized for English retrieval and consistently rank near the top of the MTEB benchmark.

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

- **Family**: BGE (BAAI General Embedding)
- **Repository**: [BAAI/bge-base-en-v1.5](https://huggingface.co/BAAI/bge-base-en-v1.5)
- **Output Dimensions**: 768
- **Max Sequence Length**: 512 tokens
- **Languages**: English (multilingual variants available)
- **License**: MIT

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers representing the text embedding |

## Tips

For best retrieval quality with BGE, prefix queries with the instruction string recommended by the model card (for example, `Represent this sentence for searching relevant passages: `). Passages should be embedded as-is without the prefix.

## Troubleshooting

- **Out of memory**: Switch to a smaller variant such as `BAAI/bge-small-en-v1.5`.
- **Slow first request**: The initial model download (~430MB) and load can take a minute; subsequent runs reuse the cache.
- **Inconsistent similarity scores**: Make sure queries and passages use the same prefix convention across your pipeline.
