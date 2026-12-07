# Qwen3 Embedding Example

This example generates text embeddings locally with Alibaba's Qwen3-Embedding model. Qwen3-Embedding is a multilingual, instruction-tuned embedding family that supports a wide range of retrieval, classification, and clustering tasks.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources for running embedding models (recommended: 8GB+ RAM)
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

- **Family**: Qwen3-Embedding
- **Repository**: [Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B)
- **Output Dimensions**: 1024 (configurable via Matryoshka representation)
- **Max Sequence Length**: 32,768 tokens
- **Languages**: 100+ languages (multilingual)
- **License**: Apache 2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of floating-point numbers representing the text embedding |

## Tips

Qwen3-Embedding is instruction-aware. For retrieval, prepend an instruction such as `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery: ` to the query text, and embed documents without the instruction. The 0.6B checkpoint is a good balance of quality and footprint; larger 4B/8B variants are available.

## Troubleshooting

- **Out of memory**: Reduce `max_concurrent_count`, use a smaller dtype, or switch to a smaller variant.
- **Slow first request**: The initial model download (~1.2GB) and load can take a few minutes.
- **Suboptimal retrieval quality**: Check that queries carry the instruction prefix while passages do not.
