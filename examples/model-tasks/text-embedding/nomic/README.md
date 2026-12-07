# Nomic Embed Text Example

This example generates text embeddings locally with Nomic AI's `nomic-embed-text-v1.5`. The v1.5 release uses Matryoshka Representation Learning so you can truncate the output to shorter dimensions without retraining.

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
     -d '{"input": {"text": "search_query: Machine learning is transforming technology"}}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your input parameters
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"text": "search_query: Machine learning is transforming technology"}'
   ```

## Component Details

- **Family**: Nomic Embed
- **Repository**: [nomic-ai/nomic-embed-text-v1.5](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5)
- **Output Dimensions**: 768 (truncatable to 512, 256, 128, 64 via Matryoshka)
- **Max Sequence Length**: 8,192 tokens
- **Languages**: English
- **License**: Apache 2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers representing the text embedding |

## Tips

Nomic Embed **requires** task-specific prefixes: `search_query: ` for retrieval queries, `search_document: ` for passages, `classification: ` for classification inputs, and `clustering: ` for clustering. Mismatched prefixes degrade quality.

## Troubleshooting

- **Download requires trust_remote_code**: This example already sets `trust_remote_code: true`.
- **Out of memory**: Truncate the embedding to a lower Matryoshka dimension.
- **Poor retrieval quality**: Confirm every input has the correct task prefix.
