# Text Reranking Example (GTE Reranker ModernBERT Base)

This example reranks candidate texts against a query locally using Alibaba's GTE Reranker ModernBERT Base, a cross-encoder built on the ModernBERT backbone. It targets fast, long-context reranking for RAG and search pipelines with better latency than larger multilingual rerankers.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run a base-sized cross-encoder (recommended: 4GB+ RAM, GPU optional)
- Internet connection for the initial model download (~600MB)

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

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your query, candidate texts, and `top_k`
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{
     "query": "What is the capital of France?",
     "texts": ["Paris is the capital of France.", "Berlin is the capital of Germany."],
     "top_k": 2
   }'
   ```

## Component Details

- **Model**: [Alibaba-NLP/gte-reranker-modernbert-base](https://huggingface.co/Alibaba-NLP/gte-reranker-modernbert-base)
- **Family**: GTE reranker on a ModernBERT encoder (cross-encoder)
- **Parameters**: ~150M
- **Max Input Length**: 8192 tokens (long-context capable via ModernBERT)
- **Languages**: Primarily English (ModernBERT is English-focused)
- **Use Cases**: Second-stage reranking for RAG retrievers, search result refinement, pairwise relevance scoring
- **License**: Apache-2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `ranked` | object[] | Top-K `{index, score}` entries sorted by relevance (descending) |

`index` points back into the input `texts` array — join on it if you need to recover document metadata.

## Tips

- **When to use this vs. BGE Reranker v2 m3**: GTE / ModernBERT is lighter and faster per pair, especially on CPU, and shines on English. Pick `BAAI/bge-reranker-v2-m3` if you need strong multilingual support.
- **Long context without chunking**: ModernBERT's 8k context lets you rerank fairly long passages directly; you avoid the usual 512-token truncation of BERT-era rerankers.
- **Pipeline placement**: Retrieve top-100 with a fast bi-encoder or BM25, then rerank those 100 — do not run the reranker over your whole corpus.
- **Alternatives**:
  - `Alibaba-NLP/gte-reranker-modernbert-large` — bigger, more accurate (if the repo is available to you)
  - `BAAI/bge-reranker-base` / `bge-reranker-v2-m3` — multilingual options
  - `cross-encoder/ms-marco-MiniLM-L-6-v2` — ultra-light English-only

## Troubleshooting

- **Scores all very close**: Cross-encoder scores are unnormalized logits; absolute values are not probabilities. Compare relative ordering, not raw magnitudes.
- **Slow on long passages**: ModernBERT quadratic attention still grows with sequence length — truncate inputs or batch fewer pairs per request on CPU.
- **Index out of range**: Ensure the `top_k` you pass does not exceed `len(texts)`; the reranker returns at most `len(texts)` entries.
