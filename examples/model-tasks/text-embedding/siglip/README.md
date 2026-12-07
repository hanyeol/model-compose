# SigLIP Text Embedding Example

This example generates text embeddings locally with Google's SigLIP (Sigmoid Loss for Language-Image Pre-training) model. SigLIP replaces CLIP's softmax contrastive loss with a sigmoid loss, often yielding better zero-shot and retrieval quality at the same scale. Like CLIP, its text and image encoders share a joint embedding space for cross-modal retrieval.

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
     -d '{"input": {"text": "a photo of a cat"}}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your input parameters
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"text": "a photo of a cat"}'
   ```

## Component Details

- **Family**: SigLIP (Google)
- **Repository**: [google/siglip-base-patch16-256](https://huggingface.co/google/siglip-base-patch16-256)
- **Output Dimensions**: 768
- **Max Sequence Length**: 64 tokens
- **Languages**: English (primarily)
- **License**: Apache 2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers representing the text embedding |

## Tips

SigLIP uses a 64-token text limit — even stricter than CLIP's 77. Keep captions concise and factual (`a photo of ...`, `a diagram of ...`) when pairing with SigLIP image embeddings. For multilingual needs, consider SigLIP 2 or mSigLIP checkpoints on the Hub.

## Troubleshooting

- **Text truncated unexpectedly**: Inputs are capped at 64 tokens; shorten long text before embedding.
- **Slow first request**: The initial model download (~600MB) and load can take a minute.
- **Poor retrieval on long documents**: SigLIP is designed for caption-style text; use a text-only embedding model for long-form retrieval.
