# Image Embedding Example (DINOv2 ViT-B/14)

This example generates image embeddings locally using Meta AI's DINOv2 ViT-B/14. DINOv2 is a self-supervised vision backbone whose features transfer strongly to retrieval, clustering, segmentation probes, and depth estimation — all without any text alignment.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run DINOv2 base (recommended: 4GB+ RAM, GPU optional)
- Internet connection for the initial model download (~350 MB)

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

- **Model**: [facebook/dinov2-base](https://huggingface.co/facebook/dinov2-base)
- **Architecture**: `dinov2` (ViT-B/14, self-supervised distillation on LVD-142M)
- **Parameters**: ~86M
- **Output dimensions**: 768 (CLS-token embedding)
- **Input resolution**: 224x224 (automatically resized / center-cropped)
- **License**: Apache-2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 768 floating-point numbers, L2-normalized by default |

## Tips

- **DINOv2 vs. CLIP**: DINOv2 has no text tower — use it when you want pure visual similarity (near-duplicate search, visual clustering, style matching). For cross-modal (image <-> text) retrieval, use the sibling CLIP / SigLIP examples.
- **Pooling choice**:
  - `cls` — the CLS token is a strong global image descriptor (default)
  - `mean` / `max` — aggregate over patch tokens for denser representations
- **Larger variants**:
  - `facebook/dinov2-small` — 384-d, 21M params, fast
  - `facebook/dinov2-large` — 1024-d, 300M params, best quality
  - `facebook/dinov2-giant` — 1536-d, 1.1B params
- **Resolution**: DINOv2 accepts flexible input sizes; feeding square-ish images at 224-518 pixels keeps patch alignment reasonable.

## Troubleshooting

- **Low similarity between visually identical images**: Check that both inputs go through the same preprocessing / pooling; mixing `cls` and `mean` vectors breaks comparisons.
- **Slow first request**: Initial weight download (~350 MB) and load take under a minute; subsequent runs reuse the cache.
- **Trying to do image-text retrieval**: DINOv2 cannot align text; switch to CLIP or SigLIP embeddings for that use case.
