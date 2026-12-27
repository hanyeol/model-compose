# text-reranking

Rerank a candidate list of texts against a query using a cross-encoder — the query and each candidate are scored jointly in a single forward pass, so the ranker captures finer-grained query–document interactions than a dual-encoder retriever. Used as the second stage after a dense/BM25 first pass.

### BGE Reranker

BAAI's cross-encoder reranker line; `bge-reranker-v2-m3` (multilingual, built on `bge-m3`) is the current default pick for most RAG stacks. The `base` and `large` v1 checkpoints remain for English-only workloads.

- **Checkpoints**: `BAAI/bge-reranker-base`, `BAAI/bge-reranker-large`, `BAAI/bge-reranker-v2-m3`, `BAAI/bge-m3`
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 2GB` (278M–568M at fp16)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-reranking
    driver: huggingface
    model: BAAI/bge-reranker-v2-m3
    device: cuda
    max_concurrent_count: 1
    action:
      query: ${input.query}
      texts: ${input.texts}
      top_k: ${input.top_k as int | 5}
  ```

### Qwen3 Reranker

Alibaba's LLM-based cross-encoder reranker built on the Qwen3 decoder; strong multilingual and long-context behaviour. Pick the 0.6B for latency-sensitive paths; use the 4B when ranking quality matters more than throughput.

- **Checkpoints**: `Qwen/Qwen3-Reranker-0.6B`, `Qwen/Qwen3-Reranker-4B`
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 2GB` (0.6B) / `cuda: 10GB` (4B)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-reranking
    driver: huggingface
    model: Qwen/Qwen3-Reranker-0.6B
    device: cuda
    max_concurrent_count: 1
    action:
      query: ${input.query}
      texts: ${input.texts}
      top_k: ${input.top_k as int | 5}
  ```

### Jina Reranker v2

Jina AI's multilingual cross-encoder reranker (`jina-reranker-v2-base-multilingual`); 100+ languages, long-context. Commercial use requires a separate Jina license (`cc-by-nc-4.0` on HF).

- **Checkpoints**: `jinaai/jina-reranker-v2-base-multilingual`
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (278M at fp16)
- **License**: cc-by-nc-4.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-reranking
    driver: huggingface
    model: jinaai/jina-reranker-v2-base-multilingual
    device: cuda
    max_concurrent_count: 1
    action:
      query: ${input.query}
      texts: ${input.texts}
      top_k: ${input.top_k as int | 5}
  ```

### MS MARCO Cross-Encoder

The canonical sentence-transformers MiniLM cross-encoders trained on MS MARCO passage ranking. English-only, 512-token cap, but tiny and CPU-viable; pick for budget English RAG stacks or as a baseline.

- **Checkpoints**: `cross-encoder/ms-marco-MiniLM-L-6-v2`, `cross-encoder/ms-marco-MiniLM-L-12-v2`
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cpu: 1GB` (22M–34M params)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-reranking
    driver: huggingface
    model: cross-encoder/ms-marco-MiniLM-L-6-v2
    device: cpu
    max_concurrent_count: 1
    action:
      query: ${input.query}
      texts: ${input.texts}
      top_k: ${input.top_k as int | 5}
  ```

### Other (GTE, mxbai, R3)

Alibaba's `gte-reranker-modernbert-base`, Mixedbread's `mxbai-rerank-*-v2`, and Tencent's `R3-rerank-0.6b`. Pick based on your target language mix and the retrieval benchmarks you care about.

- **Checkpoints**: `Alibaba-NLP/gte-reranker-modernbert-base`, `mixedbread-ai/mxbai-rerank-base-v2`, `mixedbread-ai/mxbai-rerank-large-v2`, `tencent/R3-rerank-0.6b`
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (150M) / `cuda: 2GB` (0.6B)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-reranking
    driver: huggingface
    model: Alibaba-NLP/gte-reranker-modernbert-base
    device: cuda
    max_concurrent_count: 1
    action:
      query: ${input.query}
      texts: ${input.texts}
      top_k: ${input.top_k as int | 5}
  ```
