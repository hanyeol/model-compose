# image-text-to-text

Vision-language models (VLMs) — architectures that accept one or more images plus a text prompt and emit text. Covers the generalist chat-style VLMs (Qwen-VL, LLaVA, InternVL, Idefics3), the document-OCR VLMs (LightOnOCR, GLM-OCR, PaddleOCR-VL, MinerU), and specialized agents (UI-TARS, Reka Edge, Moondream). Routed through `huggingface` (`AutoModelForImageTextToText`), `vllm`, or `custom`.

### Qwen4

Alibaba's December 2026 natively multimodal flagship — `Qwen4-35B-A3B` is a MoE with ~35B total / 3.8B active parameters plus ~20.5B PLE weights, accepting text, image, and video in a single interleaved sequence with a 1M-token context. Pick this for frontier open-weight multimodal reasoning when you can afford the MoE memory footprint; use the FP8 variant to fit on a single H-class card.

- **Checkpoints**: `Qwen/Qwen4-35B-A3B`, `Qwen/Qwen4-35B-A3B-FP8`
- **Format / Driver**: `safetensors` / `huggingface` (`auto`) · `vllm` · `sglang`
- **Devices**: CUDA (H200×1 at bf16; ≥48 GB class at FP8). Video input adds temporal frames and inflates activation memory.
- **Runtime**: `native` (huggingface) OR `virtualenv` (vllm, sglang).
- **Demands (estimated)**: `cuda: 112GB` (bf16 — MoE needs all experts resident) / `cuda: 56GB` (FP8).
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    model: Qwen/Qwen4-35B-A3B-FP8
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```

### Qwen2.5-VL

Alibaba's second-generation VLM — a Qwen2.5-LM backbone paired with a native-resolution ViT that handles arbitrary aspect ratios without tiling. Default pick for general-purpose image Q&A at 3B/7B/72B scales when you want a well-rounded open-weight VLM.

- **Checkpoints**: `Qwen/Qwen2.5-VL-3B-Instruct` (also 7B / 72B variants)
- **Format / Driver**: `safetensors` / `huggingface` (`qwen2.5-vl`)
- **Devices**: CUDA (RTX 4090 class — 24 GB covers 3B/7B comfortably; 72B requires H200×1+).
- **Runtime**: `native`.
- **Demands (estimated)**: ~7 GB CUDA for 3B at bf16; ~16 GB for 7B; ~150 GB for 72B. Follows the LLM rule `cuda ≈ 2 × params_B × 1.2` for the backbone plus ~1-2 GB for the ViT.
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: qwen2.5-vl
    model: Qwen/Qwen2.5-VL-3B-Instruct
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```

### Qwen2-VL

Previous-generation Qwen VLM (2B / 7B / 72B). Still useful on constrained hardware where even the 3B Qwen2.5-VL footprint is tight, or when reproducing older benchmark baselines.

- **Checkpoints**: `Qwen/Qwen2-VL-2B-Instruct`, `Qwen/Qwen2-VL-7B-Instruct`
- **Format / Driver**: `safetensors` / `huggingface` (`qwen2-vl`)
- **Devices**: CUDA (RTX 4090 class — 24 GB).
- **Runtime**: `native`.
- **Demands (estimated)**: ~5 GB CUDA for 2B at bf16; ~16 GB for 7B.
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: qwen2-vl
    model: Qwen/Qwen2-VL-2B-Instruct
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```

### InternVL

OpenGVLab's VLM family combining InternViT with Llama/Qwen/Mistral-based LLMs; the "3" generation adds mixed-precision training and native multi-image support. Pick InternVL when you want strong document and chart reasoning per parameter.

- **Checkpoints**: `OpenGVLab/InternVL2-2B`, `OpenGVLab/InternVL2-8B`, `OpenGVLab/InternVL3-14B`
- **Format / Driver**: `safetensors` / `huggingface` (`internvl`). Requires `trust_remote_code: true` (repo ships custom modeling code).
- **Devices**: CUDA (RTX 4090 class — 24 GB covers up to 14B at bf16).
- **Runtime**: `native`.
- **Demands (estimated)**: ~5 GB for 2B at bf16; ~16 GB for 8B; ~28 GB for 14B (offload text encoder for 24 GB cards).
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: internvl
    model:
      provider: huggingface
      repository: OpenGVLab/InternVL2-2B
      trust_remote_code: true
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```

### LLaVA

The original LLaVA-1.5 pairing — CLIP ViT-L/14 encoder + Vicuna/Llama-2 chat backbone joined through a two-layer MLP projector. Pick LLaVA when you want the most widely-reproduced VLM baseline or when matching published papers.

- **Checkpoints**: `llava-hf/llava-1.5-7b-hf`, `llava-hf/llava-1.5-13b-hf`
- **Format / Driver**: `safetensors` / `huggingface` (`llava`)
- **Devices**: CUDA (RTX 4090 class — 24 GB).
- **Runtime**: `native`.
- **Demands (estimated)**: ~16 GB for 7B at bf16; ~28 GB for 13B.
- **License**: `llama2`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: llava
    model: llava-hf/llava-1.5-7b-hf
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```

### LLaVA-NeXT

LLaVA v1.6 — swaps in dynamic high-resolution image tiling and a stronger decoder (Mistral-7B, Vicuna, Llama-3 variants). Pick it over LLaVA-1.5 when the image has fine detail (documents, charts, dense scenes).

- **Checkpoints**: `llava-hf/llava-v1.6-mistral-7b-hf`, `llava-hf/llava-v1.6-vicuna-7b-hf` (also 34B, Llama-3 variants)
- **Format / Driver**: `safetensors` / `huggingface` (`llava-next`)
- **Devices**: CUDA (RTX 4090 class — 24 GB for 7B; 34B needs H200×1).
- **Runtime**: `native`.
- **Demands (estimated)**: ~16 GB for 7B at bf16 (plus a bit for extra image tokens from dynamic tiling).
- **License**: `apache-2.0` / `llama2` (varies by decoder).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: llava-next
    model: llava-hf/llava-v1.6-mistral-7b-hf
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```

### Idefics3

HuggingFace's SigLIP + Llama-3 8B VLM with native support for interleaved, multi-image prompts (e.g. few-shot image Q&A, document series). Pick Idefics3 when the workload is inherently multi-image.

- **Checkpoints**: `HuggingFaceM4/Idefics3-8B-Llama3`
- **Format / Driver**: `safetensors` / `huggingface` (`idefics3`)
- **Devices**: CUDA (RTX 4090 class — 24 GB).
- **Runtime**: `native`.
- **Demands (estimated)**: ~18 GB CUDA at bf16 (8B Llama-3 + SigLIP vision tower).
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: idefics3
    model: HuggingFaceM4/Idefics3-8B-Llama3
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```

### LightOnOCR / olmOCR (document OCR VLMs)

Small purpose-built VLMs for end-to-end document transcription — render a page image, get markdown with tables, equations, and front-matter. LightOnOCR-2 is the 1B HF-native option; `olmOCR-2-7B-1025-FP8` from AllenAI is the stronger 7B option (ships FP8 and runs well via vLLM).

- **Checkpoints**: `lightonai/LightOnOCR-2-1B`, `allenai/olmOCR-2-7B-1025-FP8`
- **Format / Driver**: `safetensors` / `huggingface` (`lighton-ocr`) or `vllm` for the FP8 olmOCR variant.
- **Devices**: CUDA (RTX 4090 class — 24 GB covers both).
- **Runtime**: `native` for the HF path; `virtualenv` for the vLLM path (recipe uses a vLLM-pinned worker).
- **Demands (estimated)**: ~3 GB for 1B at bf16; ~10 GB for 7B FP8.
- **License**: `apache-2.0`. Requires transformers ≥ 5.0 for the HF path.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: lighton-ocr
    model: lightonai/LightOnOCR-2-1B
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 2048
      params:
        do_sample: false
  ```

### GLM-OCR / PaddleOCR-VL / MinerU (document OCR via `auto`)

Additional document-OCR VLMs that ship custom modeling code and route through `architecture: auto` (`AutoModelForImageTextToText`). GLM-OCR is Zhipu's open-weight transcriber; PaddleOCR-VL-1.5 is Baidu's; MinerU 2.5 is OpenDataLab's dense-math-friendly layout-aware model.

- **Checkpoints**: `zai-org/GLM-OCR`, `PaddlePaddle/PaddleOCR-VL-1.5`, `opendatalab/MinerU2.5-Pro-2604-1.2B`
- **Format / Driver**: `safetensors` / `huggingface` (`auto`). GLM-OCR requires `trust_remote_code: true`.
- **Devices**: CUDA (RTX 4090 class — 24 GB; all three fit comfortably at bf16).
- **Runtime**: `native`.
- **Demands (estimated)**: 1-2B class → ~3-5 GB CUDA at bf16.
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: auto
    model:
      provider: huggingface
      repository: zai-org/GLM-OCR
      trust_remote_code: true
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 2048
      params:
        do_sample: false
  ```

### Qwen unified (`auto`)

Qwen3.6-27B and similar unified text+image Qwen checkpoints that are not routed through the dedicated `qwen2.5-vl` architecture. Load via `architecture: auto` so `AutoModelForImageTextToText` picks the right head.

- **Checkpoints**: `Qwen/Qwen3.6-27B`
- **Format / Driver**: `safetensors` / `huggingface` (`auto`)
- **Devices**: CUDA (RTX 4090 class — 24 GB tight; H200×1 for comfort at bf16).
- **Runtime**: `native`.
- **Demands (estimated)**: ~55 GB CUDA at bf16 for 27B (apply `cpu_offload: model` or use a quantized checkpoint for 24 GB-class hardware).
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: auto
    model: Qwen/Qwen3.6-27B
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```

### Muse-Glimmer / Ling-VL / GLM-4.6V (`auto`, OpenRouter-listed)

Large open-weight VLMs sourced from the OpenRouter open-weights list. All route through `architecture: auto`. Pick these when you want OpenRouter-parity local inference on larger (30B-125B) VLMs.

- **Checkpoints**: `meta-models/Muse-Glimmer-30B`, `inclusionAI/Ling-3.0-flash-VL`, `zai-org/GLM-4.6V`
- **Format / Driver**: `safetensors` / `huggingface` (`auto`) · also usable through `vllm` / `sglang`.
- **Devices**: CUDA (RTX 4090 ~ DGX Spark depending on checkpoint size).
- **Runtime**: `native`.
- **Demands (estimated)**: Follows the VLM rule — ~60 GB for 30B at bf16, ~250 GB for 125B. Use FP8/AWQ quantized checkpoints when available.
- **License**: `apache-2.0` / `mit` (varies).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: auto
    model: meta-models/Muse-Glimmer-30B
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```

### Reka Edge / Moondream (`auto`, custom-code VLMs)

Compact VLMs tuned for edge inference — Reka Edge-2603 is a 7B multi-modal assistant; Moondream 3.1 is a 9B-A2B MoE caption/VQA model. Both ship custom modeling code and require `trust_remote_code: true`.

- **Checkpoints**: `RekaAI/reka-edge-2603`, `moondream/moondream3.1-9B-A2B`
- **Format / Driver**: `safetensors` / `huggingface` (`auto`). Requires `trust_remote_code: true`.
- **Devices**: CUDA (RTX 4090 class — 24 GB).
- **Runtime**: `native`.
- **Demands (estimated)**: ~16 GB for 7B at bf16; ~6 GB for Moondream-9B-A2B (MoE active ~2B).
- **License**: `other` (Reka), `apache-2.0` (Moondream — check specific repo).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: auto
    model:
      provider: huggingface
      repository: RekaAI/reka-edge-2603
      trust_remote_code: true
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```

### UI-TARS (GUI agent)

ByteDance's VLM fine-tuned as a GUI-grounding agent — give it a screenshot and a task description, get back click/scroll/type actions. Pick it when you're building an autonomous browser or OS agent, not for generic image Q&A.

- **Checkpoints**: `ByteDance-Seed/UI-TARS-1.5-7B`
- **Format / Driver**: `safetensors` / `huggingface` (`auto`) · also `vllm` / `sglang`.
- **Devices**: CUDA (RTX 4090 class — 24 GB).
- **Runtime**: `native`.
- **Demands (estimated)**: ~16 GB CUDA at bf16 (7B Qwen2-VL-based backbone).
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-text-to-text
    driver: huggingface
    architecture: auto
    model: ByteDance-Seed/UI-TARS-1.5-7B
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt as text}
      max_output_length: 512
      params:
        do_sample: false
  ```
