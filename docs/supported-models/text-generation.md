# text-generation

Prompt-to-text free-form generation with a base causal LM — no chat template is applied. Unlike `chat-completion`, inputs come in as a single `text:` / `prompt:` string and the model emits raw continuation text. LoRA adapters can be composed on top of the base model via `peft_adapter:` for style and domain adaptation.

### Qwen4

Alibaba's December 2026 multimodal flagship served as a base decoder — `Qwen4-35B-A3B` is a MoE with ~35B total / 3.8B active parameters plus ~20.5B PLE weights, with a 1M-token context. Pick this when you want the largest open-weight Qwen base for raw continuation / completion work and can afford MoE-class memory; use the FP8 variant to halve VRAM.

- **Checkpoints**: `Qwen/Qwen4-35B-A3B`, `Qwen/Qwen4-35B-A3B-FP8`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CUDA (H200×1 at bf16; ≥48 GB class at FP8)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 112GB` (bf16 — MoE needs all experts resident) / `cuda: 56GB` (FP8)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-generation
    driver: vllm
    model: Qwen/Qwen4-35B-A3B-FP8
    device: cuda
    max_concurrent_count: 1
    runtime: virtualenv
    options:
      max_model_len: 32768
      gpu_memory_utilization: 0.9
    action:
      prompt: ${input.prompt as text}
      max_output_length: 1024
  ```

### Qwen3

Alibaba's small dense decoder line, instruction-tuned and fast on consumer GPUs — a good default for lightweight generation, drafting, and local prototyping. The 0.6B variant runs comfortably on CPU; the 4B is the sweet spot for an RTX-4090-class box.

- **Checkpoints**: `Qwen/Qwen3-0.6B`, `Qwen/Qwen3.5-4B`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CPU (0.6B) / CUDA (RTX 4090 class)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 2GB` (0.6B) / `cuda: 10GB` (4B at bf16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-generation
    driver: huggingface
    model: Qwen/Qwen3-0.6B
    max_concurrent_count: 1
    action:
      prompt: ${input.prompt as text}
      max_output_length: 32768
  ```

### SmolLM3

HuggingFace's 3B decoder-only model trained on 11T tokens with GQA + NoPE for long-context (up to 128k via YARN) and six natively supported European languages. Pick this when you need a small, open, strong-quality English generator that fits on a single consumer GPU or on CPU.

- **Checkpoints**: `HuggingFaceTB/SmolLM3-3B`
- **Format / Driver**: `safetensors` / `huggingface` · `vllm` · `sglang`
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang)
- **Demands (estimated)**: `cuda: 8GB` (3B at bf16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-generation
    driver: huggingface
    model: HuggingFaceTB/SmolLM3-3B
    max_concurrent_count: 1
    action:
      prompt: ${input.prompt as text}
      max_output_length: 2048
  ```

### LoRA adapters

Compose one or more LoRA adapters on top of a base causal LM — useful for stacking an instruction-following persona (Alpaca) on top of another (Guanaco) and controlling each contribution via `weight:`. The base model path is a regular HF repo; adapters are loaded via `peft_adapter:`.

- **Checkpoints**: `tloen/alpaca-lora-7b`, `plncmm/guanaco-lora-7b` (adapters) on top of a 7B base (e.g. `meta-llama/Llama-2-7b-hf`)
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CUDA (RTX 4090 class — 7B base + adapters)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 16GB` (7B base at fp16 + small LoRA deltas)
- **License**: mit (alpaca-lora) · apache-2.0 (guanaco-lora); base license applies separately
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-generation
    driver: huggingface
    model: meta-llama/Llama-2-7b-hf
    peft_adapter:
      - type: lora
        name: alpaca
        model: tloen/alpaca-lora-7b
      - type: lora
        name: assistant
        model: plncmm/guanaco-lora-7b
    max_concurrent_count: 1
    action:
      text: ${input.prompt as text}
      max_output_length: 2048
      peft_adapter:
        - name: alpaca
          weight: 0.7
        - name: assistant
          weight: 0.8
      params:
        temperature: 0.7
        top_p: 0.9
  ```

### Qwen2 (GGUF)

Pre-quantized Qwen2-7B-Instruct served through `llama.cpp` — the pragmatic path when you want a 7B-class generator on a laptop CPU or a modest GPU without pulling in the full torch stack.

- **Checkpoints**: `Qwen/Qwen2-7B-Instruct-GGUF` (e.g. `qwen2-7b-instruct-q4_k_m.gguf`)
- **Format / Driver**: `gguf` / `llamacpp`
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 5GB` (7B at Q4_K_M) / `cpu: 6GB` RAM
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-generation
    driver: llamacpp
    model:
      provider: huggingface
      repository: Qwen/Qwen2-7B-Instruct-GGUF
      filename: qwen2-7b-instruct-q4_k_m.gguf
    device: cpu
    context_length: 4096
    n_batch: 512
    preload: true
    action:
      text: ${input.prompt as text}
      max_output_length: 1024
      params:
        do_sample: true
        temperature: 0.7
        top_k: 40
        top_p: 0.9
  ```
