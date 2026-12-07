# Text Embedding Example (SFR-Embedding-Mistral)

This example generates text embeddings locally using Salesforce's SFR-Embedding-Mistral, a Mistral-7B-based embedding model fine-tuned for high-quality retrieval and semantic search. SFR-Embedding-Mistral consistently scores near the top of the MTEB English retrieval leaderboard.

## Prerequisites

- model-compose installed and available in your PATH
- A GPU with **16GB+ VRAM strongly recommended** (SFR-Embedding-Mistral is a 7B parameter model); CPU inference is possible but very slow
- System RAM: 32GB+ recommended if running on CPU
- Internet connection for the initial model download (~14GB of weights)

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
   - Enter your text
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"text": "Machine learning is transforming technology"}'
   ```

## Component Details

- **Model**: [Salesforce/SFR-Embedding-Mistral](https://huggingface.co/Salesforce/SFR-Embedding-Mistral)
- **Family**: Mistral-7B backbone with sentence-transformers mean-pooling head
- **Parameters**: ~7B (note: much heavier than typical sentence-transformer encoders)
- **Output Dimensions**: 4096
- **Max Sequence Length**: 32,768 tokens
- **Use Cases**: High-accuracy semantic search, dense retrieval for RAG, clustering, re-ranking features
- **License**: CC-BY-NC-4.0 (research / non-commercial use only — check before production use)

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json | Array of 4096 floating-point numbers |

## Tips

- **Why a 7B embedding model**: SFR-Embedding-Mistral trades compute for quality — it is far more expensive to run than MiniLM-sized encoders but delivers state-of-the-art retrieval scores on MTEB. Use it when retrieval quality is the bottleneck.
- **VRAM budget**: The model needs roughly 14GB in fp16; an A10, L4, RTX 4090, or Apple Silicon with ample unified memory is a reasonable target. Quantization (int8 / int4) is required to fit on smaller GPUs.
- **Normalization**: Downstream similarity usually assumes L2-normalized vectors. Normalize at indexing / query time if your vector store does not do it for you.
- **Lighter alternatives**:
  - `BAAI/bge-small-en-v1.5` — ~33M params, 384-d, very fast
  - `BAAI/bge-base-en-v1.5` — 110M params, 768-d, good baseline
  - `sentence-transformers/all-mpnet-base-v2` — 110M params, 768-d, classic choice

## Troubleshooting

- **Out of memory**: Switch to a smaller embedding model, or load SFR-Embedding-Mistral in 8-bit / 4-bit precision.
- **Very slow first request**: First-time weight download (~14GB) plus model load can take several minutes; subsequent requests reuse the cache.
- **License concerns**: SFR-Embedding-Mistral is licensed CC-BY-NC-4.0. If you need commercial use, pick a permissively licensed alternative like BGE or E5.
