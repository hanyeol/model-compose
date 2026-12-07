# E5 Text Embedding Example

This example generates text embeddings locally with Microsoft's E5 (EmbEddings from bidirectional Encoder representations) model. E5 is trained with a weakly-supervised contrastive objective on a large web-scale corpus and excels at retrieval tasks.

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
     -d '{"input": {"text": "query: Machine learning is transforming technology"}}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your input parameters
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"text": "query: Machine learning is transforming technology"}'
   ```

## Component Details

- **Family**: E5 (Microsoft)
- **Repository**: [intfloat/e5-base-v2](https://huggingface.co/intfloat/e5-base-v2)
- **Output Dimensions**: 768
- **Max Sequence Length**: 512 tokens
- **Languages**: English (multilingual variant `intfloat/multilingual-e5-base` available)
- **License**: MIT

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers representing the text embedding |

## Tips

E5 **requires** input prefixes. Use `query: ` for queries and `passage: ` for documents before embedding. Skipping the prefix noticeably degrades retrieval quality. Smaller (`e5-small-v2`) and larger (`e5-large-v2`) variants exist with the same prefix convention.

## Troubleshooting

- **Poor retrieval quality**: Verify every input is prefixed with `query: ` or `passage: ` as appropriate.
- **Out of memory**: Switch to `intfloat/e5-small-v2` for a lighter footprint.
- **Slow first request**: The initial model download (~440MB) and load can take a minute; subsequent runs reuse the cache.
