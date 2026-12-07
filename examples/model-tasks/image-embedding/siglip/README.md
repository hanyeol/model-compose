# Image Embedding Example (SigLIP base)

This example generates image embeddings locally with Google's SigLIP (Sigmoid Loss for Language-Image Pre-training) base model at patch16 resolution 256. SigLIP consistently outperforms CLIP of the same size on zero-shot classification and retrieval benchmarks, thanks to its sigmoid pairwise loss and larger effective batch size at train time.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run SigLIP base (recommended: 4GB+ RAM, GPU optional)
- Internet connection for the initial model download (~800 MB)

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

- **Model**: [google/siglip-base-patch16-256](https://huggingface.co/google/siglip-base-patch16-256)
- **Architecture**: `siglip` (ViT-B/16 image tower + text tower, 768-d shared latent)
- **Output dimensions**: 768
- **Input resolution**: 256x256 (automatically resized)
- **License**: Apache-2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers, L2-normalized by default |

## Tips

- **Image-text matching**: Pair with text embeddings from the **same** `google/siglip-base-patch16-256` checkpoint; cosine similarity between the two vectors gives you zero-shot alignment scores.
- **SigLIP vs CLIP**: SigLIP's sigmoid loss decouples pair scores from the batch, so fixed temperature scaling is baked in — raw cosine similarities are directly interpretable, no softmax over a batch required.
- **Larger variants**: For higher recall, use `google/siglip-large-patch16-384` (1024-d, 384x384) or `google/siglip2-base-patch16-224` (SigLIP 2 line).

## Troubleshooting

- **Out of memory**: SigLIP base is small; if you still hit OOM, check for other co-resident components in the same compose file.
- **Slow first request**: Initial weight download (~800 MB) and load can take a minute; subsequent runs reuse the cache.
- **Low similarity on in-distribution pairs**: Verify you are comparing SigLIP image embeddings to SigLIP *text* embeddings from the same checkpoint — cross-model embeddings are not compatible.
