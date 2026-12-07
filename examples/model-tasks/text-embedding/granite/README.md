# IBM Granite Embedding Example

This example generates text embeddings locally with IBM's `granite-embedding-english-r2` model. The Granite Embedding family is designed for enterprise workloads, with permissive licensing and a focus on safety and reliability.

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

- **Family**: IBM Granite Embedding
- **Repository**: [ibm-granite/granite-embedding-english-r2](https://huggingface.co/ibm-granite/granite-embedding-english-r2)
- **Output Dimensions**: 768
- **Max Sequence Length**: 8,192 tokens
- **Languages**: English
- **License**: Apache 2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers representing the text embedding |

## Tips

Granite Embedding does not require instruction prefixes; queries and documents are embedded the same way. IBM trains the Granite family with enterprise data compliance in mind, which makes it a common pick for regulated environments.

## Troubleshooting

- **Out of memory**: Consider the smaller variant `ibm-granite/granite-embedding-small-english-r2`.
- **Slow first request**: The initial model download (~500MB) and load can take a minute; subsequent runs reuse the cache.
- **Low retrieval quality**: Verify that queries and passages are embedded consistently and that similarity is computed on normalized vectors.
