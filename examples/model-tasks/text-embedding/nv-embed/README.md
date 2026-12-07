# NVIDIA NV-Embed Example

This example generates text embeddings locally with NVIDIA's `NV-Embed-v2` model. NV-Embed is a decoder-based embedding model that has reached top positions on the MTEB leaderboard, offering strong zero-shot retrieval quality.

## Prerequisites

- model-compose installed and available in your PATH
- A CUDA-capable GPU with at least 16GB VRAM is strongly recommended (the model is ~15GB on disk)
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

- **Family**: NVIDIA NV-Embed
- **Repository**: [nvidia/NV-Embed-v2](https://huggingface.co/nvidia/NV-Embed-v2)
- **Output Dimensions**: 4096
- **Max Sequence Length**: 32,768 tokens
- **Languages**: English (primarily)
- **License**: CC-BY-NC-4.0 (non-commercial)

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 4096 floating-point numbers representing the text embedding |

## Tips

NV-Embed is task- and instruction-aware. Follow the retrieval instruction template from the model card for best results on query inputs, and embed passages without instructions. Because of the licensing terms, confirm acceptable use before deploying commercially.

## Troubleshooting

- **Download requires trust_remote_code**: This example already sets `trust_remote_code: true`.
- **Out of memory**: NV-Embed-v2 is large; use a GPU with sufficient VRAM or consider a smaller model such as BGE or GTE for CPU-only environments.
- **Slow first request**: The initial model download (~15GB) and load can take several minutes.
