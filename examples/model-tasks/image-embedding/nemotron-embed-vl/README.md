# Image Embedding Example (Llama Nemotron Embed VL 1B v2)

This example generates image embeddings locally using NVIDIA's Llama Nemotron Embed VL 1B v2, a compact multimodal embedding model built on the Llama Nemotron family. It is designed to produce shared image / text embeddings for cross-modal retrieval and multimodal RAG.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run a 1B multimodal embedding model (recommended: 8GB+ RAM, GPU with 4GB+ VRAM for reasonable latency)
- Internet connection for the initial model download (~2GB)

> This example sets `trust_remote_code: true` because the Nemotron Embed VL repository ships custom modeling code that is required to load the multimodal pipeline.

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

- **Model**: [nvidia/llama-nemotron-embed-vl-1b-v2](https://huggingface.co/nvidia/llama-nemotron-embed-vl-1b-v2)
- **Family**: Llama Nemotron Embed VL (multimodal embedding model)
- **Architecture**: Resolved via `architecture: auto`; the repo requires `trust_remote_code: true`
- **Parameters**: ~1B
- **Use Cases**: Cross-modal (image <-> text) retrieval, multimodal RAG indexing, visual similarity search within a shared embedding space
- **License**: See the model card on HuggingFace (NVIDIA Open Model License / check before commercial use)

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Multimodal embedding vector (L2-normalized when `normalize: true`) |

## Tips

- **Why a multimodal embedding model**: Unlike DINOv2 (vision-only) or pure text encoders, Nemotron Embed VL projects images and text into a shared space, so you can search image collections with text queries and vice versa.
- **Pairing with a text encoder**: For text queries, embed the query with the same Nemotron Embed VL pipeline (its text side) rather than a different model — otherwise the two spaces will not align.
- **trust_remote_code**: The repo ships custom modeling classes; the `trust_remote_code: true` flag is required. Only enable this for repos you trust.
- **Pooling / normalize**: `pooling: cls` and `normalize: true` are the standard defaults for retrieval. Mean pooling over patch tokens can help dense tasks but must be applied consistently to index and query.
- **Alternatives**:
  - `openai/clip-vit-base-patch32` / `large` — classic CLIP, widely studied
  - `google/siglip-base-patch16-224` — stronger SigLIP alternative
  - `facebook/dinov2-base` — vision-only, no text alignment

## Troubleshooting

- **`trust_remote_code` prompt or error**: The repo requires executing custom code. Confirm you trust the source before enabling it.
- **Mismatched image / text similarity**: Ensure both modalities go through this same model's image and text pipelines; mixing with CLIP or a different embedder will not share a vector space.
- **Slow first request**: Initial weight download (~2GB) and model load take under a minute; subsequent runs reuse the cache.
