# Text Reranking Model Task Example — Qwen3 Reranker

This example demonstrates how to rerank a list of candidate texts against a query using Alibaba's `Qwen3-Reranker-0.6B` cross-encoder model via model-compose's built-in `text-reranking` task with HuggingFace transformers.

## Overview

A reranker reads the query and each candidate text together and produces a precise relevance score — much more accurate than a bi-encoder's independent embedding dot product. The typical retrieve-then-rerank pattern is:

1. Retrieve top-100 candidates with a fast bi-encoder or BM25
2. Rerank those 100 with a cross-encoder to get the true top-5 or top-10
3. Feed the reranked context into an LLM

### About Qwen3-Reranker-0.6B

- **Developer**: Alibaba (Qwen team)
- **Architecture**: Qwen3-based cross-encoder (0.6B params)
- **Languages**: Multilingual (100+), with strong performance on English and Chinese
- **License**: Apache 2.0
- **Strengths**: Modern decoder-style architecture, strong on MTEB/BEIR reranking benchmarks, compact 0.6B footprint

## Prerequisites

- model-compose installed and available in your PATH
- ~8GB RAM (GPU optional but recommended)
- Disk space: ~1.5GB for the model weights
- Internet access for the one-time model download

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Call the API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "query": "What is the capital of France?",
         "texts": [
           "Paris is the capital and most populous city of France.",
           "Berlin is the capital of Germany.",
           "The Eiffel Tower is located in Paris.",
           "Tokyo is the capital of Japan."
         ],
         "top_k": 2
       }
     }'
   ```

3. **Web UI:** open http://localhost:8081 and enter the query, texts, and `top_k`.

4. **CLI:**
   ```bash
   model-compose run --input '{"query": "...", "texts": ["..."], "top_k": 3}'
   ```

## Component Details

- **Type**: Model component with `text-reranking` task
- **Driver**: `huggingface`
- **Model**: `Qwen/Qwen3-Reranker-0.6B`
- **Concurrency**: `max_concurrent_count: 1` to keep GPU memory bounded

### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `query` | text | Yes | - | Query to score candidate texts against |
| `texts` | text[] | Yes | - | Candidate texts to rerank |
| `top_k` | integer | No | 5 | Number of top-scoring results to return |

### Output

The workflow returns `ranked` as an array of `{ "index": int, "score": float }` objects, sorted by score descending. `index` refers back to the position in the input `texts` array — join on it to recover the original payload.

## Troubleshooting

1. **Out of memory**: Lower `batch_size` or truncate long texts via `max_input_length`.
2. **Model download fails**: Check internet connection and that you have ~1.5GB free.
3. **Slow inference**: Enable GPU with `device: cuda:0` (or `mps` on Apple Silicon).
4. **Texts truncated unexpectedly**: Qwen3-Reranker supports long contexts; raise `max_input_length` if your passages are being cut.
