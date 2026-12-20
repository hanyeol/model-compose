# typed-decision

Return a schema-constrained verdict (e.g. `choice`, `score`, `noul`) from unstructured text without generating free-form tokens. The driver runs the model in a scoring mode: per field, it computes a probability distribution over the allowed values and picks the top one. All current families are shipped as custom drivers in isolated virtualenvs because they bundle non-stock inference code (pointer heads, LoRA merges, RLCD heads).

### Kev

Jared Palmer's Kev-4B — a Qwen3.5-4B base with a LoRA adapter and a pointer head bundled in one checkpoint. Reads per-question schemas (`noul` / `choice` / `score`) and emits per-candidate probabilities. Pick when you want a single 4B model that handles mixed decision types in one call.

- **Checkpoints**: `jaredpalmer/kev-4b`
- **Format / Driver**: `safetensors` / `custom` (`kev`)
- **Devices**: CUDA (RTX 4090 class) / Apple Silicon (MLX backend)
- **Runtime**: `virtualenv` (requires Python 3.12)
- **Demands (estimated)**: `cuda: 10GB` (4B at bf16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: typed-decision
    driver: custom
    family: kev
    model: jaredpalmer/kev-4b
    backend: auto
    max_state_length: 8192
    max_branch_length: 8192
    max_concurrent_count: 1
    runtime:
      type: virtualenv
      driver: pyenv
      python: "3.12.6"
      path: .venv/kev
    action:
      text: ${input.text as text}
      schema: ${input.schema as json}
      return_probabilities: true
      return_logits: false
  ```

### Nimble

Bespoke Labs' Nimble-9B — a LoRA adapter trained on top of Qwen3.5-9B for typed decisions over a flat `enum` / `boolean` field schema. The driver merges the adapter onto the base once and caches the merged weights. Pick when you need higher ceiling than Kev at the cost of a bigger GPU.

- **Checkpoints**: `bespokelabs/Bespoke-Nimble-9B` (adapter) + `Qwen/Qwen3.5-9B` (base)
- **Format / Driver**: `safetensors` / `custom` (`nimble`)
- **Devices**: CUDA (RTX 4090 class, BF16-capable)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 20GB` (9B merged at bf16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: typed-decision
    driver: custom
    family: nimble
    model: bespokelabs/Bespoke-Nimble-9B
    base_model: Qwen/Qwen3.5-9B
    precision: bfloat16
    max_concurrent_count: 1
    runtime:
      type: virtualenv
      driver: python
      path: .venv/nimble
    action:
      text: ${input.text as text}
      schema: ${input.schema as json}
      return_probabilities: true
      return_logits: false
  ```

### Laya

Convai Innovations' Laya — a compact ModernBERT / mmBERT encoder plus an RLCD head, shipped as three preset subfolders (`english`, `multilingual`, `typed-decisions`). Pick the encoder-only option when latency matters: it is the fastest typed-decision model in the set.

- **Checkpoints**: `convaiinnovations/laya` (presets: `english`, `multilingual`, `typed-decisions`)
- **Format / Driver**: `safetensors` / `custom` (`laya`)
- **Devices**: CUDA (RTX 4090 class) / CPU
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 2GB` (295M–395M at fp16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: typed-decision
    driver: custom
    family: laya
    preset: multilingual
    fast: false
    max_concurrent_count: 1
    runtime:
      type: virtualenv
      driver: python
      path: .venv/laya
    action:
      text: ${input.text as text}
      schema: ${input.schema as json}
      return_probabilities: true
      return_logits: false
  ```

### Clef

Cloudflare's Clef — a multimodal (text + optional image) typed-decision model. Accepts an image alongside the state when present, otherwise behaves as text-only. Pick when verdicts need to consider a paired image (e.g. content moderation).

- **Checkpoints**: `Cloudflare/clef`
- **Format / Driver**: `safetensors` / `custom` (`clef`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: 4GB`
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: typed-decision
    driver: custom
    family: clef
    max_concurrent_count: 1
    runtime:
      type: virtualenv
      driver: python
      path: .venv/clef
    action:
      text: ${input.text as text}
      image: ${input.image as image}
      schema: ${input.schema as json}
      return_probabilities: true
      return_logits: false
  ```
