# Text Reranking Model Task Example — MS MARCO MiniLM L-6

This example demonstrates how to rerank a list of candidate texts against a query using the lightweight `cross-encoder/ms-marco-MiniLM-L-6-v2` cross-encoder via model-compose's built-in `text-reranking` task with HuggingFace transformers.

## Overview

A reranker reads the query and each candidate text together and produces a precise relevance score — much more accurate than a bi-encoder's independent embedding dot product. The typical retrieve-then-rerank pattern is:

1. Retrieve top-100 candidates with a fast bi-encoder or BM25
2. Rerank those 100 with a cross-encoder to get the true top-5 or top-10
3. Feed the reranked context into an LLM

### About MS MARCO MiniLM L-6 v2

- **Developer**: UKP Lab / sentence-transformers team
- **Architecture**: MiniLM cross-encoder (~22M params, 6 layers)
- **Training Data**: MS MARCO passage ranking dataset
- **Languages**: English (monolingual)
- **Max Input Length**: 512 tokens per (query + text) pair
- **License**: Apache 2.0
- **Strengths**: Ultra-lightweight (~90MB), fast on CPU, battle-tested for English passage ranking

## Prerequisites

- model-compose installed and available in your PATH
- ~4GB RAM (CPU is fine; GPU not required for this size)
- Disk space: ~90MB for the model weights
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
- **Model**: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- **Concurrency**: `max_concurrent_count: 1` (small model; serial execution is simple and fine)

### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `query` | text | Yes | - | Query to score candidate texts against |
| `texts` | text[] | Yes | - | Candidate texts to rerank |
| `top_k` | integer | No | 5 | Number of top-scoring results to return |

### Output

The workflow returns `ranked` as an array of `{ "index": int, "score": float }` objects, sorted by score descending. `index` refers back to the position in the input `texts` array — join on it to recover the original payload.

## Troubleshooting

1. **Poor results on non-English queries**: This model is English-only; use `bge-reranker-v2-m3`, `jina-reranker-v2-base-multilingual`, or `Qwen3-Reranker-0.6B` for multilingual reranking.
2. **Texts over 512 tokens**: Model context is 512 tokens per (query, text) pair; longer inputs will be truncated — consider pre-chunking long passages.
3. **Model download fails**: Check internet connection and that you have ~100MB free.
4. **Score range confusion**: MS MARCO scores are raw logits (not 0-1 probabilities); compare relatively, not absolutely.
