# chat-completion

Conversational LLM generation with chat templates and tool calling. Inputs are a list of `role`/`content` messages; outputs are the model's assistant turn. All families load through `task: chat-completion` with one of three drivers: `huggingface` for the stock transformers path (easy, single-GPU friendly), `vllm` / `sglang` for high-throughput serving (required in practice for large MoE models), and `llamacpp` for pre-quantized GGUF checkpoints on CPU or small GPU.

### Qwen4

Alibaba's December 2026 multimodal flagship — `Qwen4-35B-A3B` is a natively multimodal MoE with ~35B total main parameters / 3.8B active plus ~20.5B Per-Layer N-gram Embedding (PLE), accepts text + image + video, and advertises a 1M-token context. Pick this when you want the newest open-weight Qwen generation; serve the FP8 variant to halve VRAM. (Qwen4-Max is API-only and not loadable here.)

- **Checkpoints**: `Qwen/Qwen4-35B-A3B`, `Qwen/Qwen4-35B-A3B-FP8`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (H200×1 at bf16 / RTX 4090 48 GB class at FP8)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 112GB` (bf16 — MoE needs all experts resident) / `cuda: 56GB` (FP8)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model: Qwen/Qwen4-35B-A3B-FP8
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 32768
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### Qwen3 / Qwen3.5 / Qwen3.6 / Qwen3.8

Alibaba's flagship open-weight line, spanning 0.6B dense checkpoints up to ~180B MoE (`Qwen3.5-122B-A10B`, `Qwen3.6-35B-A3B`). Covers instruct, reasoning (`Qwen3.6` thinking mode emits `<think>…</think>` spans), coder (`Qwen3-Coder-Next`), and FP8-native variants (`Qwen3.8-27B-FP8`, `Qwen3.8-Flash-Next`). Default pick when you want an open-weight chat model with broad tool-calling, long-context support, and strong quantization coverage.

- **Checkpoints**: `Qwen/Qwen3-0.6B`, `Qwen/Qwen3-4B-Instruct-2507`, `Qwen/Qwen3.5-4B`, `Qwen/Qwen3.5-9B`, `Qwen/Qwen3.5-122B-A10B`, `Qwen/Qwen3.6-35B-A3B`, `Qwen/Qwen3.8-27B`, `Qwen/Qwen3.8-27B-FP8`, `Qwen/Qwen3.8-Flash-Next`, `Qwen/Qwen3-Coder-Next`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class for ≤9B dense) / CUDA ≥ 48 GB (27B dense) / H200×1 (122B / 35B-A3B MoE)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 2GB` (0.6B) / `cuda: 10GB` (4B) / `cuda: 20GB` (9B) / `cuda: 70GB` (35B-A3B bf16 — vLLM needs all experts resident) / `cuda: 36GB` (Qwen3.8-27B-FP8)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model: Qwen/Qwen3.6-35B-A3B
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 4096
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### Google Gemma 4

Google's open-weight successor to Gemma 3 — dense `E2B` / `E4B` / `31B` checkpoints plus a `26B-A4B` MoE variant (3.8B active). Instruction-tuned, multimodal-capable backbone with strong small-model quality; `E2B` and `E4B` are designed for on-device inference.

- **Checkpoints**: `google/gemma-4-E2B-it`, `google/gemma-4-E4B-it`, `google/gemma-4-26B-A4B-it`, `google/gemma-4-31B-it`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CPU (E2B) / CUDA (RTX 4090 class)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 5GB` (E2B) / `cuda: 10GB` (E4B) / `cuda: 52GB` (26B-A4B MoE) / `cuda: 62GB` (31B dense)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: google/gemma-4-E4B-it
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### Microsoft Phi 4

Microsoft's 15B dense reasoning-oriented model — small enough for a single RTX-4090 but competitive with far larger models on math and code benchmarks. Pick this when you want a compact chat model that punches above its weight and has broad GGUF / AWQ / FP8 / BnB quantization coverage.

- **Checkpoints**: `microsoft/phi-4`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 30GB` (15B at bf16)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: microsoft/phi-4
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### OpenAI gpt-oss

OpenAI's first open-weight chat line — `gpt-oss-20b` (21B total / ~3.6B active, 32 experts) and `gpt-oss-120b` (117B total / ~5.1B active, 128 experts), both native MXFP4. The `safeguard` variant is a verdict LLM for policy classification. Pick the 20B when you want an MoE model that fits on a single 16 GB GPU at MXFP4.

- **Checkpoints**: `openai/gpt-oss-20b`, `openai/gpt-oss-120b`, `openai/gpt-oss-safeguard-20b`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class for 20B at MXFP4) / CUDA ≥ 80 GB (120B)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 16GB` (20B at MXFP4) / `cuda: 80GB` (120B at MXFP4)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: openai/gpt-oss-20b
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### Meta Llama 4 Scout / Guard 4

Meta's MoE successor to the Llama 3 line — `Llama-4-Scout-17B-16E-Instruct` is a 17B-active / ~109B-total MoE with iRoPE for very long contexts, and `Llama-Guard-4-12B` is the safety verdict sibling. Scout is Meta's answer to fitting a frontier-class MoE on a single server GPU via 4-bit quantization.

- **Checkpoints**: `meta-llama/Llama-4-Scout-17B-16E-Instruct`, `meta-llama/Llama-Guard-4-12B`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class for Guard-4-12B) / CUDA ≥ 80 GB (Scout at fp16; fits RTX 4090 via INT4)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 24GB` (Guard 4 12B) / `cuda: 220GB` (Scout bf16, MoE needs all experts resident) / `cuda: 55GB` (Scout INT4)
- **License**: llama4 · other (Guard)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: meta-llama/Llama-4-Scout-17B-16E-Instruct
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### DeepSeek V4

DeepSeek's large MoE line — `DeepSeek-V4.1-Flash` (~763B, native FP8, vLLM-only) and `DeepSeek-V4-Pro` (~1599B). Among the largest open-weight chat models shipped, aimed at frontier-quality serving on H200×4–×8 clusters.

- **Checkpoints**: `deepseek-ai/DeepSeek-V4.1-Flash`, `deepseek-ai/DeepSeek-V4-Pro`
- **Format / Driver**: `safetensors` / `vllm` (HF / SGLang partial)
- **Devices**: CUDA H200×4 (V4.1-Flash) / H200×8 (V4-Pro)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 760GB` (V4.1-Flash native FP8) / `cuda: 1600GB` (V4-Pro bf16 across 8× H200)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model: deepseek-ai/DeepSeek-V4.1-Flash
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 4096
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### MoonshotAI Kimi K2.x

Moonshot's trillion-parameter-class MoE chat family (`Kimi-K2.6`, `Kimi-K2.7-Code`, ~1027B total). Vendor-targeted for very long-context agentic and code workflows, requires an 8× H200 node.

- **Checkpoints**: `moonshotai/Kimi-K2.6`, `moonshotai/Kimi-K2.7-Code`
- **Format / Driver**: `safetensors` / `vllm` · `sglang`
- **Devices**: CUDA H200×8
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 2050GB` (1T bf16 across 8× H200)
- **License**: other
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model: moonshotai/Kimi-K2.6
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 4096
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### Z.ai GLM 4.5 / 4.7 / 5.3

Z.ai's GLM chat line — `GLM-4.5-Air` (31B dense, consumer-friendly), `GLM-4.7-Flash` (MoE), and the native-FP8 `GLM-5.3` / `GLM-5.3-Flash` flagships (hundreds-of-billions MoE). Note that `GLM-5.3-Flash` has no HF-transformers path — serve with vLLM/SGLang.

- **Checkpoints**: `zai-org/GLM-4.5-Air`, `zai-org/GLM-4.7-Flash`, `zai-org/GLM-5.3`, `zai-org/GLM-5.3-Flash`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang` (5.3-Flash is vLLM/SGLang only)
- **Devices**: CUDA (RTX 4090 class for 4.5-Air) / CUDA H200×4 (5.3)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 62GB` (GLM-4.5-Air 31B dense) / `cuda: 750GB` (GLM-5.3 native FP8)
- **License**: mit · other
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: zai-org/GLM-4.5-Air
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### NVIDIA Nemotron 3 / 3.5

NVIDIA's open-weight MoE line, ranging from the 4B `Content-Safety` verdict LLM up to the 550B `Ultra`. Includes reasoning variants (`Nemotron-3-Nano-Omni-30B-A3B-Reasoning-BF16`) and the lightweight `Nemotron-3.5-Lightning-30B-A3B`.

- **Checkpoints**: `nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-FP8`, `nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16`, `nvidia/Nemotron-3-Nano-Omni-30B-A3B-Reasoning-BF16`, `nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16`, `nvidia/Nemotron-3.5-Content-Safety`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class for Content-Safety 4B) / CUDA ≥ 60 GB (30B-A3B variants) / H200×4 (Ultra 550B)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 8GB` (Content-Safety 4B) / `cuda: 60GB` (30B-A3B MoE) / `cuda: 120GB` (Super 120B FP8) / `cuda: 1100GB` (Ultra 550B bf16)
- **License**: other
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: nvidia/Nemotron-3-Nano-Omni-30B-A3B-Reasoning-BF16
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### Mistral Large / Small / Devstral / Ministral

Mistral's 2025-2026 chat lineup — `Mistral-Large-4-1T-A52B` (1T MoE, native FP8-block), `Mistral-Small-4-119B-2603` (dense), `Devstral-2-123B-Instruct-2512` (coder), and the compact `Ministral-3` family at 3B / 8B / 14B. `Large 4` requires `trust_remote_code: true`; Small-4 and Ministral-3 are vLLM/SGLang-only.

- **Checkpoints**: `mistralai/Mistral-Large-4-1T-A52B`, `mistralai/Mistral-Small-4-119B-2603`, `mistralai/Devstral-2-123B-Instruct-2512`, `mistralai/Ministral-3-3B-Instruct-2512`, `mistralai/Ministral-3-8B-Instruct-2512`, `mistralai/Ministral-3-14B-Instruct-2512`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class for Ministral-3) / CUDA ≥ 80 GB (119B / 123B) / H200×8 (Large-4 1T)
- **Runtime**: `native` (huggingface, where supported) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 6GB` (Ministral-3B) / `cuda: 16GB` (8B) / `cuda: 30GB` (14B) / `cuda: 240GB` (119B bf16) / `cuda: 1000GB` (Large-4 FP8 across 8× H200)
- **License**: apache-2.0 · other
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model:
      repository: mistralai/Mistral-Large-4-1T-A52B
      trust_remote_code: true
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 4096
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### Cohere Command A / North

Cohere Labs' flagship enterprise chat model — `c4ai-command-a-03-2025` is a 111B dense model with 256K context, trained on 23 languages and tuned for RAG, tool use, and coding. `North-Mini-Code-1.0` is the lightweight coder sibling. Pick Command A for multilingual enterprise agents with long context.

- **Checkpoints**: `CohereForAI/c4ai-command-a-03-2025`, `CohereLabs/North-Mini-Code-1.0`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class for North-Mini) / CUDA ≥ 80 GB (Command A 111B)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 60GB` (North-Mini 30B) / `cuda: 220GB` (Command A 111B bf16)
- **License**: cc-by-nc-4.0 (Command A) · apache-2.0 (North-Mini)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: CohereForAI/c4ai-command-a-03-2025
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### Reka Flash 3

Reka AI's 21B general-purpose reasoning model, trained from scratch with synthetic+public SFT and RLOO. Emits explicit reasoning spans before the final answer. Competitive with proprietary mini-reasoning models at a size that still fits on a single RTX-4090-class GPU.

- **Checkpoints**: `RekaAI/reka-flash-3`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 42GB` (21B at bf16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: RekaAI/reka-flash-3
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### IBM Granite 4.2 / Guardian

IBM's enterprise-focused dense decoder line — `granite-4.2-8b` is a small, well-documented chat model with native reasoning capabilities, and `granite-guardian-3.0-2b` is the compact safety verdict sibling.

- **Checkpoints**: `ibm-granite/granite-4.2-8b`, `ibm-granite/granite-guardian-3.0-2b`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 4GB` (Guardian 2B) / `cuda: 18GB` (Granite 4.2 8B)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: ibm-granite/granite-4.2-8b
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### LiquidAI LFM2.5

Liquid AI's second-generation hybrid foundation models, combining short-convolution blocks with sparse GQA for CPU-friendly decoding. `LFM2.5-2.6B` is a dense on-device model; `LFM2.5-24B-A2B` is a 24B sparse MoE with ~2B active per token. Pick LFM2.5 when you need fast CPU/edge inference.

- **Checkpoints**: `LiquidAI/LFM2.5-2.6B`, `LiquidAI/LFM2.5-24B-A2B`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 6GB` (2.6B) / `cuda: 48GB` (24B-A2B MoE)
- **License**: other
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: LiquidAI/LFM2.5-2.6B
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### Tencent Hy3 / Hy-MT2

Tencent's open chat line — `Hy3` is the general-purpose chat flagship, and `Hy-MT2-1.8B / 7B / 30B-A3B` is a dedicated multilingual-translation causal-LM family covering 33 languages. The 1.8B and 7B Hy-MT2 variants are HF-only (no vLLM).

- **Checkpoints**: `tencent/Hy3`, `tencent/Hy-MT2-1.8B`, `tencent/Hy-MT2-7B`, `tencent/Hy-MT2-30B-A3B`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang` (1.8B / 7B are HF only)
- **Devices**: CUDA (RTX 4090 class for Hy-MT2 ≤ 7B) / CUDA ≥ 80 GB (Hy-MT2 30B-A3B) / H200×2 (Hy3)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 4GB` (Hy-MT2 1.8B) / `cuda: 16GB` (7B) / `cuda: 60GB` (30B-A3B) / `cuda: 600GB` (Hy3 ~299B)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: tencent/Hy-MT2-7B
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### MiniMax M3

MiniMax's MoE chat line — `MiniMax-M3` (~220B) and `MiniMax-M3.1-Flash` (~427B), both with native MXFP8+NVFP4 formats. vLLM/SGLang-only.

- **Checkpoints**: `MiniMaxAI/Minimax-M3`, `MiniMaxAI/MiniMax-M3.1-Flash`
- **Format / Driver**: `safetensors` / `vllm` · `sglang`
- **Devices**: CUDA H200×1 (M3) / CUDA H200×2 (M3.1-Flash)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 220GB` (M3 bf16) / `cuda: 430GB` (M3.1-Flash bf16)
- **License**: other
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model: MiniMaxAI/Minimax-M3
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 4096
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### Nous Hermes 4

NousResearch's fine-tune of a Llama-3-400B-class base into a 406B chat model. Pick this when you want a large, community-tuned, openly-licensed general-purpose assistant.

- **Checkpoints**: `NousResearch/Hermes-4-405B`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA H200×2
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 810GB` (406B bf16 across 2× H200)
- **License**: llama3
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: NousResearch/Hermes-4-405B
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### StepFun Step 3.7

StepFun's 198B sparse MoE with ~11B active per token, 256K context, and three selectable reasoning depths. vLLM / SGLang only.

- **Checkpoints**: `stepfun-ai/Step-3.7-Flash`
- **Format / Driver**: `safetensors` / `vllm` · `sglang`
- **Devices**: CUDA H200×1
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 200GB` (201B bf16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model: stepfun-ai/Step-3.7-Flash
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 4096
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### Xiaomi MiMo V2.6

Xiaomi's large RL-tuned MoE chat flagships — `MiMo-V2.6-Flash-RL` (~311B) and `MiMo-V2.6-Pro-RL` (~1T), both with native FP8+MXFP4 quantization. vLLM/SGLang only.

- **Checkpoints**: `XiaomiMiMo/MiMo-V2.6-Flash-RL`, `XiaomiMiMo/MiMo-V2.6-Pro-RL`
- **Format / Driver**: `safetensors` / `vllm` · `sglang`
- **Devices**: CUDA H200×2 (Flash) / H200×8 (Pro)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 310GB` (Flash native FP8) / `cuda: 1024GB` (Pro native FP8)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model: XiaomiMiMo/MiMo-V2.6-Flash-RL
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 4096
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### Thinking Machines Inkling

Mira Murati's Thinking Machines Lab's first open-weight model line — a ~1T sparse MoE with 41B active per token, 1M-token context, and native multimodal (text / image / audio) inputs. `Inkling-Small` is the compact 266B sibling; `Inkling` is the full-scale ~952B. vLLM/SGLang only.

- **Checkpoints**: `thinkingmachines/Inkling-Small`, `thinkingmachines/Inkling`
- **Format / Driver**: `safetensors` / `vllm` · `sglang`
- **Devices**: CUDA H200×2 (Small) / H200×8 (Inkling)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 270GB` (Small bf16) / `cuda: 950GB` (Inkling bf16 across 8× H200)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model: thinkingmachines/Inkling-Small
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 4096
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### inclusionAI Ling 3.0 Flash

Ant Group's Ling-3.0-Flash — a 124B hybrid-attention MoE (KDA + Gated MLA) with 5.1B active per token (1/64 sparsity, 512 routed experts). Positioned as a cost-efficient open alternative to 1T-class flagships for long-context chat.

- **Checkpoints**: `inclusionAI/Ling-3.0-flash`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA DGX Spark class (124B MoE)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 128GB` (124B bf16)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: inclusionAI/Ling-3.0-flash
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### Reflection Beam

Reflection AI's `Beam-1.0-501B-A23B` — a 501B total / 23B active MoE chat model.

- **Checkpoints**: `reflection/Beam-1.0-501B-A23B`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA H200×4
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 500GB` (501B bf16 across 4× H200)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model: reflection/Beam-1.0-501B-A23B
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 4096
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### Nex AGI Nex-N2.5

Nex AGI's open chat line — `Nex-N2.5-mini` (~35B dense) and `Nex-N2.5-Pro` (~397B, native FP8).

- **Checkpoints**: `nex-agi/Nex-N2.5-mini`, `nex-agi/Nex-N2.5-Pro`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA DGX Spark (mini) / H200×2 (Pro)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 70GB` (mini 35B bf16) / `cuda: 400GB` (Pro native FP8)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: nex-agi/Nex-N2.5-mini
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### Meta Muse Spark Open

Meta's community-released `Muse-Spark-Open-816B-A42B` — an 816B total / 42B active MoE. vLLM/SGLang only.

- **Checkpoints**: `meta-models/Muse-Spark-Open-816B-A42B`
- **Format / Driver**: `safetensors` / `vllm` · `sglang`
- **Devices**: CUDA H200×4
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 820GB` (816B bf16 across 4× H200)
- **License**: other
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: vllm
    model: meta-models/Muse-Spark-Open-816B-A42B
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 4096
      gpu_memory_utilization: 0.9
    action:
      messages: ${input.messages}
      max_output_length: 1024
      params:
        temperature: 0.7
  ```

### Meituan LongCat 2.0

Meituan's 1776B flagship MoE chat model. Requires `trust_remote_code: true`; H200×8 serving.

- **Checkpoints**: `meituan-longcat/LongCat-2.0`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA H200×8
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 1800GB` (1776B bf16 across 8× H200)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: meituan-longcat/LongCat-2.0
    trust_remote_code: true
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### Recursive Flint

Recursive SI's `flint` — a 40B DGX-Spark-class model. HF and vLLM only (no SGLang).

- **Checkpoints**: `RecursiveSI/flint`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm`
- **Devices**: CUDA DGX Spark (40B dense)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm)
- **Demands (estimated)**: `cuda: 80GB` (40B bf16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: RecursiveSI/flint
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### XingChen Xing4.0

XingChen-AGI's `Xing4.0-29B-A4B` — a 31B MoE with 4B active per token. Requires `trust_remote_code: true`; HF transformers only.

- **Checkpoints**: `XingChen-AGI/Xing4.0-29B-A4B`
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CUDA (RTX 4090 class — fits one 48 GB GPU)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 62GB` (31B bf16, MoE needs all experts resident)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: XingChen-AGI/Xing4.0-29B-A4B
    trust_remote_code: true
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### Other small models

Small open models that don't form a family — `SmolLM3-3B` (HuggingFace's 3B generator, also usable as a lightweight chat backbone) and `sqlcoder-7b-2` (Defog's NL→SQL specialist).

- **Checkpoints**: `HuggingFaceTB/SmolLM3-3B`, `defog/sqlcoder-7b-2`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 8GB` (SmolLM3 3B) / `cuda: 16GB` (sqlcoder 7B)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: huggingface
    model: HuggingFaceTB/SmolLM3-3B
    device: cuda
    max_concurrent_count: 1
    action:
      messages: ${input.messages}
      params:
        temperature: 0.7
  ```

### Llama 3.2 Instruct (GGUF)

Meta's Llama-3.2-1B-Instruct in a pre-quantized GGUF package, served through `llama.cpp` — the smallest fully local chat model in the matrix, happy on a CPU or a modest GPU.

- **Checkpoints**: `hugging-quants/Llama-3.2-1B-Instruct-Q4_K_M-GGUF` (`llama-3.2-1b-instruct-q4_k_m.gguf`)
- **Format / Driver**: `gguf` / `llamacpp`
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` / `cpu: 1GB` RAM (1B at Q4_K_M)
- **License**: llama3.2
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: llamacpp
    model:
      provider: huggingface
      repository: hugging-quants/Llama-3.2-1B-Instruct-Q4_K_M-GGUF
      filename: llama-3.2-1b-instruct-q4_k_m.gguf
    context_length: 4096
    n_batch: 512
    preload: true
    action:
      messages: ${input.messages}
      max_output_length: 1024
      streaming: true
      params:
        do_sample: true
        temperature: 0.7
        top_p: 0.9
  ```

### PrismML Ternary Bonsai 2

Prism ML's ternary-quantized GGUF chat models (9B and 27B). Only the `Q2_0` variant is officially supported by stock `llama.cpp` — the companion `PQ2_0` / `PTQ1_0` quantizations require Prism's custom kernel fork and will fail with mainline llama-cpp-python.

- **Checkpoints**: `prism-ml/Ternary-Bonsai-2-9B-gguf`, `prism-ml/Ternary-Bonsai-2-27B-gguf` (`Q2_0` only)
- **Format / Driver**: `gguf` / `llamacpp` (`dflash` / `qwen35`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 3GB` (9B Q2_0) / `cuda: 8GB` (27B Q2_0)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: chat-completion
    driver: llamacpp
    model:
      provider: huggingface
      repository: prism-ml/Ternary-Bonsai-2-9B-gguf
      filename: ternary-bonsai-2-9b-Q2_0.gguf
    context_length: 4096
    n_batch: 512
    preload: true
    action:
      messages: ${input.messages}
      max_output_length: 1024
      streaming: true
      params:
        do_sample: true
        temperature: 0.7
        top_p: 0.9
  ```
