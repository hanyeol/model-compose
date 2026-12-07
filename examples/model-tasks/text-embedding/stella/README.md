# Stella Text Embedding Example

This example generates text embeddings locally with the Stella model from NovaSearch. Stella is a strong English embedding model built on a distilled Transformer backbone and consistently performs well across MTEB retrieval and classification tasks.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources for running embedding models (recommended: 8GB+ RAM)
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

- **Family**: Stella (NovaSearch)
- **Repository**: [NovaSearch/stella_en_400M_v5](https://huggingface.co/NovaSearch/stella_en_400M_v5)
- **Output Dimensions**: 1024 (supports Matryoshka truncation to 256/512/768)
- **Max Sequence Length**: 8,192 tokens
- **Languages**: English
- **License**: MIT

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of floating-point numbers representing the text embedding |

## Tips

Stella supports instruction-aware encoding. For retrieval, use the recommended search prompt from the model card on queries only. The Matryoshka layout lets you truncate the vector to a smaller dimensionality for storage without retraining.

## Troubleshooting

- **Download requires trust_remote_code**: This example already sets `trust_remote_code: true`; keep it enabled to load Stella's custom modeling files.
- **Out of memory**: Reduce `max_concurrent_count`, use a lower dtype, or truncate the embedding dimension.
- **Slow first request**: The initial model download (~1.6GB) and load can take a few minutes.
