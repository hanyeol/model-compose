# text-embedding

Encode a text passage into a dense vector for retrieval, clustering, semantic search, or RAG. All families below load through `task: text-embedding`; the HF driver picks the right pooling head per architecture (`sbert`, `bert`, `clip`, `siglip`, `xclip`).

### SBERT (Sentence-Transformers)

The canonical sentence-embedding family built on BERT/DistilBERT/MPNet backbones with mean-pooling, trained by UKP Lab. Pick this when you want a small, fast, well-studied baseline for English sentence similarity or symmetric search.

- **Checkpoints**: `sentence-transformers/all-MiniLM-L6-v2`, `sentence-transformers/all-MiniLM-L12-v2`, `sentence-transformers/all-mpnet-base-v2`, `sentence-transformers/multi-qa-mpnet-base-dot-v1`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`) · `vllm` · `sglang`
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (23M–110M params at fp16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: sentence-transformers/all-MiniLM-L6-v2
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### BGE (BAAI General Embedding)

BAAI's flagship retrieval embedding line, trained with contrastive pre-training and hard negatives. `bge-m3` is a multilingual multi-granularity model (dense + sparse + multi-vector in one checkpoint) and is the default pick when you need multilingual retrieval.

- **Checkpoints**: `BAAI/bge-base-en-v1.5`, `BAAI/bge-large-en-v1.5`, `BAAI/bge-small-en-v1.5`, `BAAI/bge-small-zh-v1.5`, `BAAI/bge-m3`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`) · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 2GB` (24M–568M params at fp16)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: BAAI/bge-m3
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### Qwen3-Embedding

Alibaba's LLM-style embedding family built on the Qwen3 decoder backbone with last-token pooling; strong on MTEB and well suited to long-context, instruction-conditioned retrieval. Pick the 8B variant when quality dominates over cost.

- **Checkpoints**: `Qwen/Qwen3-Embedding-0.6B`, `Qwen/Qwen3-Embedding-4B`, `Qwen/Qwen3-Embedding-8B`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`) · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 2GB` (0.6B) / `cuda: 10GB` (4B) / `cuda: 20GB` (8B)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: Qwen/Qwen3-Embedding-8B
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### GTE (General Text Embeddings)

Alibaba DAMO Academy's retrieval line, covering small BERT-style encoders through Qwen2-based 7B LLM encoders and the ModernBERT variant. `gte-multilingual-base` is a strong lightweight choice for mixed-language search.

- **Checkpoints**: `thenlper/gte-small`, `thenlper/gte-base`, `thenlper/gte-large`, `Alibaba-NLP/gte-Qwen2-1.5B-instruct`, `Alibaba-NLP/gte-Qwen2-7B-instruct`, `Alibaba-NLP/gte-modernbert-base`, `Alibaba-NLP/gte-multilingual-base`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`) · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (small–large BERT) / `cuda: 4GB` (1.5B) / `cuda: 18GB` (7B)
- **License**: mit · apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: Alibaba-NLP/gte-Qwen2-7B-instruct
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### E5 (Microsoft)

Microsoft's contrastively trained embedding family covering compact BERT encoders and the 7B Mistral-based instruct variant. Use the multilingual variants for cross-language retrieval; use `e5-mistral-7b-instruct` when you want the highest MTEB quality in the family.

- **Checkpoints**: `intfloat/e5-small-v2`, `intfloat/e5-base-v2`, `intfloat/e5-large-v2`, `intfloat/e5-mistral-7b-instruct`, `intfloat/multilingual-e5-small`, `intfloat/multilingual-e5-large`, `intfloat/multilingual-e5-large-instruct`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`) · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (33M–335M) / `cuda: 16GB` (e5-mistral-7b)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: intfloat/e5-mistral-7b-instruct
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### Stella

NovaSearch's compact dense encoder line (MRL-trained Matryoshka embeddings) that punches above its weight on MTEB. Pick when you want strong English retrieval quality at sub-1.5B parameters.

- **Checkpoints**: `NovaSearch/stella_en_1.5B_v5`, `NovaSearch/stella_en_400M_v5`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (400M) / `cuda: 4GB` (1.5B)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: NovaSearch/stella_en_1.5B_v5
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### Snowflake Arctic Embed

Snowflake's retrieval-tuned encoder family with v2 variants focused on multilingual search. Pick when you want an Arctic-licensed, open encoder vetted on BEIR/MTEB.

- **Checkpoints**: `Snowflake/snowflake-arctic-embed-s`, `Snowflake/snowflake-arctic-embed-m-v2.0`, `Snowflake/snowflake-arctic-embed-l-v2.0`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (33M–335M)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: Snowflake/snowflake-arctic-embed-l-v2.0
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### Nomic Embed

Nomic's open encoder family (BERT and ModernBERT backbones) with v2 adding mixture-of-experts for multilingual coverage. Requires `trust_remote_code: true` because the pooling head lives in the repo.

- **Checkpoints**: `nomic-ai/nomic-embed-text-v1.5`, `nomic-ai/nomic-embed-text-v2-moe`, `nomic-ai/modernbert-embed-base`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (149M–305M)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model:
      provider: huggingface
      repository: nomic-ai/nomic-embed-text-v1.5
      trust_remote_code: true
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### Jina Embeddings v2

Jina AI's long-context (8K) encoder family, with per-language base checkpoints (en/de/es/zh) and a code-specialised variant. Requires `trust_remote_code: true`.

- **Checkpoints**: `jinaai/jina-embeddings-v2-small-en`, `jinaai/jina-embeddings-v2-base-en`, `jinaai/jina-embeddings-v2-base-de`, `jinaai/jina-embeddings-v2-base-es`, `jinaai/jina-embeddings-v2-base-zh`, `jinaai/jina-embeddings-v2-base-code`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (33M–161M)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model:
      provider: huggingface
      repository: jinaai/jina-embeddings-v2-base-en
      trust_remote_code: true
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### IBM Granite Embedding

IBM's compact retrieval encoder line (r2 generation) with English and multilingual variants licensed Apache-2.0. Good fit when you need an enterprise-friendly license and small footprint.

- **Checkpoints**: `ibm-granite/granite-embedding-english-r2`, `ibm-granite/granite-embedding-small-english-r2`, `ibm-granite/granite-embedding-97m-multilingual-r2`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (30M–149M)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: ibm-granite/granite-embedding-english-r2
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### NVIDIA NV-Embed / Nemotron

NVIDIA's LLM-based embedders — `NV-Embed-v2` is a Mistral-7B derivative with a latent-attention pooling head; `llama-embed-nemotron-8b` is the Llama3-based successor. Both need `trust_remote_code: true` and ample GPU memory.

- **Checkpoints**: `nvidia/NV-Embed-v2`, `nvidia/llama-embed-nemotron-8b`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 18GB` (8B at fp16)
- **License**: other
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model:
      provider: huggingface
      repository: nvidia/NV-Embed-v2
      trust_remote_code: true
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### LiquidAI LFM2.5 Embedding

Liquid AI's LFM2.5-based encoder and encoder-only variants (350M). Pick when you want Liquid's architecture (SSM/attention hybrid) for embedding while staying lightweight.

- **Checkpoints**: `LiquidAI/LFM2.5-Embedding-350M`, `LiquidAI/LFM2.5-Encoder-350M`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`) · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (354M at fp16)
- **License**: other
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: LiquidAI/LFM2.5-Embedding-350M
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### ModernBERT

Answer.AI's modernised BERT backbone (long context, rotary attention) used as a backbone for other embedding projects. Use the base backbone directly when you fine-tune your own pooling head.

- **Checkpoints**: `answerdotai/ModernBERT-base`, `answerdotai/ModernBERT-large`
- **Format / Driver**: `safetensors` / `huggingface` (`bert`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (149M–395M)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: answerdotai/ModernBERT-base
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### CLIP (text side)

OpenAI's contrastive image/text encoder family and the LAION open re-training. Pick when you need a shared text–image embedding space (e.g., downstream image search).

- **Checkpoints**: `openai/clip-vit-base-patch32`, `openai/clip-vit-large-patch14`, `laion/CLIP-ViT-B-32-laion2B-s34B-b79K`, `laion/CLIP-ViT-H-14-laion2B-s32B-b79K`
- **Format / Driver**: `safetensors` / `huggingface` (`clip`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (86M) / `cuda: 2GB` (632M ViT-H)
- **License**: apache-2.0 · mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: openai/clip-vit-base-patch32
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### SigLIP (text side)

Google's sigmoid-loss alternative to CLIP, with the `so400m` shape-optimised variants and SigLIP-2 as the current generation. `embeddinggemma-300m` is a distilled Gemma-based text-side variant.

- **Checkpoints**: `google/siglip-base-patch16-256`, `google/siglip-so400m-patch14-224`, `google/siglip-so400m-patch14-384`, `google/siglip2-base-patch16-224`, `google/embeddinggemma-300m`
- **Format / Driver**: `safetensors` / `huggingface` (`siglip`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (200M–300M) / `cuda: 3GB` (so400m ≈ 1B)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: google/siglip-so400m-patch14-384
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```

### Other (SFR, Linq, UAE, mxbai, R3)

Assorted strong retrieval encoders — Salesforce's SFR-Embedding and Mistral variants, Linq's Mistral-based embedder, Angle's UAE-Large, Mixedbread's `mxbai-embed-large-v1`, and Tencent's R3. Pick based on MTEB performance for your target domain.

- **Checkpoints**: `Salesforce/SFR-Embedding-2_R`, `Salesforce/SFR-Embedding-Mistral`, `Linq-AI-Research/Linq-Embed-Mistral`, `WhereIsAI/UAE-Large-V1`, `mixedbread-ai/mxbai-embed-large-v1`, `tencent/R3-embedding-0.6b`
- **Format / Driver**: `safetensors` / `huggingface` (`sbert`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (335M) / `cuda: 2GB` (0.6B) / `cuda: 16GB` (7B Mistral)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-embedding
    driver: huggingface
    model: mixedbread-ai/mxbai-embed-large-v1
    device: cuda
    max_concurrent_count: 1
    action:
      text: ${input.text}
  ```
