# Image Embedding Example (CLIP ViT-B/32)

This example generates image embeddings locally with OpenAI's CLIP ViT-B/32. CLIP image embeddings share a latent space with CLIP text embeddings, making them a natural fit for image-text retrieval, zero-shot classification, and multimodal indexing.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run CLIP ViT-B/32 (recommended: 4GB+ RAM, GPU optional)
- Internet connection for the initial model download (~600 MB)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an image
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg"}'
   ```

## Component Details

- **Model**: [openai/clip-vit-base-patch32](https://huggingface.co/openai/clip-vit-base-patch32)
- **Architecture**: `clip` (ViT-B/32 image tower + text tower, shared 512-d latent)
- **Output dimensions**: 512
- **Input resolution**: 224x224 (automatically resized)
- **License**: MIT

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 512 floating-point numbers, L2-normalized by default |

## Tips

- **Image-text matching**: Pair this with a text embedding using the same `openai/clip-vit-base-patch32` checkpoint — cosine similarity between the two vectors gives you zero-shot alignment scores.
- **Larger variants**: For higher recall, use `openai/clip-vit-large-patch14` (768-d) or `laion/CLIP-ViT-H-14-laion2B-s32B-b79K` (1024-d).
- **Normalization**: Keep `normalize: true` for cosine-similarity-based retrieval; set to `false` only when you need raw projection activations.

## Troubleshooting

- **Out of memory**: CLIP B/32 is tiny; if you still hit OOM, check for other co-resident components in the same compose file.
- **Slow first request**: Initial weight download (~600 MB) and load can take a minute; subsequent runs reuse the cache.
- **Low similarity on in-distribution pairs**: Verify you are comparing CLIP image embeddings to CLIP *text* embeddings from the same checkpoint — cross-model embeddings are not compatible.
