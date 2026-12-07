# CLIP Text Embedding Example

This example generates text embeddings locally with OpenAI's CLIP (Contrastive Language-Image Pre-training) model. CLIP's text and image encoders share a joint embedding space, so text embeddings produced here can be compared directly with CLIP image embeddings for cross-modal retrieval.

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

- **Family**: CLIP (OpenAI)
- **Repository**: [openai/clip-vit-base-patch32](https://huggingface.co/openai/clip-vit-base-patch32)
- **Output Dimensions**: 512
- **Max Sequence Length**: 77 tokens
- **Languages**: English (primarily)
- **License**: MIT

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 512 floating-point numbers representing the text embedding |

## Tips

CLIP's text tower was trained on short image captions, so the 77-token input limit is strict and quality drops on long inputs. Short, descriptive captions like `a photo of ...` or `a diagram of ...` tend to produce the best cross-modal similarities with CLIP image embeddings.

## Troubleshooting

- **Text truncated unexpectedly**: Inputs are capped at 77 tokens; split or shorten long text for best results.
- **Slow first request**: The initial model download (~600MB) and load can take a minute.
- **Poor quality on long documents**: CLIP is not intended for long-form text retrieval; consider a text-only embedding model such as BGE or E5.
