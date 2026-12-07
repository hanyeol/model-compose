# Snowflake Arctic Embed Example

This example generates text embeddings locally with Snowflake's Arctic Embed model. The v2.0 series is multilingual and optimized for enterprise retrieval, combining strong accuracy with efficient inference.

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

- **Family**: Snowflake Arctic Embed
- **Repository**: [Snowflake/snowflake-arctic-embed-m-v2.0](https://huggingface.co/Snowflake/snowflake-arctic-embed-m-v2.0)
- **Output Dimensions**: 768
- **Max Sequence Length**: 8,192 tokens
- **Languages**: Multilingual (100+ languages)
- **License**: Apache 2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers representing the text embedding |

## Tips

For retrieval, Arctic Embed v2.0 recommends prepending a short instruction (see the model card) to queries. Passages are embedded as-is. The `m` size offers a good quality/latency trade-off; `l` is available if higher accuracy is needed.

## Troubleshooting

- **Out of memory**: Switch to the small variant `Snowflake/snowflake-arctic-embed-s`.
- **Slow first request**: The initial model download (~550MB) and load can take a minute; subsequent runs reuse the cache.
- **Inconsistent retrieval**: Confirm that the query instruction is applied consistently and that passages are embedded without it.
