# image-generation

Text-to-image synthesis and instruction-based image editing. Covers diffusion families whose pipelines are driven through the `huggingface` driver (SDXL UNet and the DiT lineup: FLUX, Qwen-Image, Hunyuan) as well as custom-wrapped research models routed through the `custom` driver (Ming-Image).

### FLUX.1

Black Forest Labs' 12B rectified-flow DiT (the "dev" and "schnell" lineage) — the default high-end open-weight text-to-image model, with a Kontext variant that extends it to reference-conditioned editing. Pick it when you want DALL-E-3 / Midjourney-class quality and have at least a 24 GB GPU.

- **Checkpoints**: `black-forest-labs/FLUX.1-dev`, `black-forest-labs/FLUX.1-schnell`, `black-forest-labs/FLUX.1-Kontext-dev`
- **Format / Driver**: `safetensors` / `huggingface` (`flux`, via `FluxPipeline`)
- **Devices**: CUDA (RTX 4090 class — 24 GB with `cpu_offload: [text_encoder]`) up to H200×1 for full-resident bf16.
- **Runtime**: `native`.
- **Demands (estimated)**: ~24 GB CUDA with T5 text encoder offloaded (12B transformer at bf16 ≈ 24 GB, T5-XXL ≈ 9 GB). ~33 GB fully resident.
- **License**: FLUX.1-dev non-commercial (`other`); FLUX.1-schnell `apache-2.0`. `dev` and `Kontext-dev` are gated — accept license and set `HF_TOKEN`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-generation
    driver: huggingface
    architecture: flux
    # FLUX.1-dev is gated — accept the license at https://huggingface.co/black-forest-labs/FLUX.1-dev before running; requires HF_TOKEN
    model: black-forest-labs/FLUX.1-dev
    device: cuda
    cpu_offload: [ text_encoder ]
    max_concurrent_count: 1
    action:
      prompt: ${input.prompt as text}
      width: ${input.width as integer | 1024}
      height: ${input.height as integer | 1024}
      seed: ${input.seed as integer}
      params:
        inference_steps: ${input.inference_steps as integer | 28}
        guidance_scale: ${input.guidance_scale as number | 3.5}
  ```

### FLUX.2 / FLUX.2-klein

Successors to FLUX.1 with a refreshed DiT backbone — `FLUX.2-dev` targets 24 GB-class cards with text-encoder offload, while `FLUX.2-klein-4B` is the smaller, Apache-2.0 open-weight sibling intended to fit comfortably on 16 GB-class hardware. Pick klein when you want FLUX quality with commercial-friendly licensing.

- **Checkpoints**: `black-forest-labs/FLUX.2-dev` (gated), `black-forest-labs/FLUX.2-klein-4B`
- **Format / Driver**: `safetensors` / `huggingface` (`flux-2` via `Flux2Pipeline`, `flux-2-klein` via `Flux2KleinPipeline` / `Flux2KleinInpaintPipeline`)
- **Devices**: `FLUX.2-dev` — CUDA (RTX 4090, 24 GB with `cpu_offload: [text_encoder]`) up to H200×1. `FLUX.2-klein-4B` — CUDA (RTX 4090 / 16 GB class).
- **Runtime**: `native`.
- **Demands (estimated)**: `FLUX.2-dev` ≈ ~30 GB fully resident at bf16 / ~22 GB with text encoder on CPU. `klein-4B` ≈ ~10 GB resident (3.9B transformer + VAE at bf16).
- **License**: `FLUX.2-dev` — non-commercial (`other`), gated (requires HF_TOKEN). `FLUX.2-klein-4B` — `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-generation
    driver: huggingface
    architecture: flux-2-klein
    model: black-forest-labs/FLUX.2-klein-4B
    device: cuda
    cpu_offload: [ text_encoder ]
    max_concurrent_count: 1
    action:
      prompt: ${input.prompt as text}
      width: ${input.width as integer | 1024}
      height: ${input.height as integer | 1024}
      seed: ${input.seed as integer}
      params:
        inference_steps: ${input.inference_steps as integer | 50}
        guidance_scale: ${input.guidance_scale as number | 4.0}
        max_sequence_length: 512
  ```

### Qwen-Image

Alibaba's 7B MMDiT text-to-image model with first-class Chinese prompt support, strong typography, and a Qwen2.5-VL-based text encoder. Pick it when prompts are long/multilingual or when you need in-image text rendering; the `Turbo` distilled variant trades a bit of quality for fewer steps.

- **Checkpoints**: `Qwen/Qwen-Image-2.1`, `Qwen/Qwen-Image-2.1-Turbo`
- **Format / Driver**: `safetensors` / `huggingface` (`qwen-image`, via `QwenImage21Pipeline`)
- **Devices**: CUDA (RTX 4090 class — 24 GB with `cpu_offload: model`) up to H200×1 for full-resident bf16.
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~24 GB CUDA with `cpu_offload: model` (7B DiT at bf16 ≈ 14 GB; Qwen2.5-VL text encoder ≈ 7 GB; VAE ≈ 0.5 GB). ~30 GB fully resident.
- **License**: Qwen Research License (non-commercial, `other`) for the main checkpoint; `apache-2.0` for distilled LoRA variants.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-generation
    driver: huggingface
    architecture: qwen-image
    model: Qwen/Qwen-Image-2.1
    device: cuda
    cpu_offload: model
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      prompt: ${input.prompt as text}
      negative_prompt: ${input.negative_prompt as text}
      width: ${input.width as integer | 1024}
      height: ${input.height as integer | 1024}
      seed: ${input.seed as integer}
      params:
        inference_steps: ${input.inference_steps as integer | 40}
        true_cfg_scale: ${input.true_cfg_scale as number | 1.0}
  ```

### Qwen-Image-Edit

Instruction-based image editing variant of Qwen-Image. Accepts 1-3 reference images plus a natural-language edit instruction; pick it over Kontext when the edit requires multi-reference compositing or multilingual instructions.

- **Checkpoints**: `Qwen/Qwen-Image-Edit-2509`
- **Format / Driver**: `safetensors` / `huggingface` (`qwen-image-edit`)
- **Devices**: CUDA (RTX 4090 class — 24 GB with `cpu_offload: model`) up to H200×1 for full-resident.
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~24 GB CUDA with `cpu_offload: model` (20B transformer path + Qwen2.5-VL text encoder exceeds 24 GB fully resident).
- **License**: Qwen Research License (non-commercial, `apache-2.0` codebase, gated weight terms).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-generation
    driver: huggingface
    architecture: qwen-image-edit
    model: Qwen/Qwen-Image-Edit-2509
    device: cuda
    cpu_offload: model
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      prompt: ${input.prompt as text}
      negative_prompt: ${input.negative_prompt as text}
      image: ${input.image as image}
      width: ${input.width as integer | 1024}
      height: ${input.height as integer | 1024}
      seed: ${input.seed as integer}
      params:
        inference_steps: ${input.inference_steps as integer | 40}
        true_cfg_scale: ${input.true_cfg_scale as number | 4.0}
        max_sequence_length: ${input.max_sequence_length as integer | 512}
  ```

### SDXL

Stable Diffusion XL — the Stability AI 3.5B UNet-based diffusion model that remains the most ecosystem-rich choice (LoRA/ControlNet/IP-Adapter). Pick it when you need the largest community of fine-tunes and adapters or when running on tighter VRAM budgets than FLUX.

- **Checkpoints**: `stabilityai/stable-diffusion-xl-base-1.0`, `stabilityai/stable-diffusion-xl-refiner-1.0` (plus any community SDXL checkpoint)
- **Format / Driver**: `safetensors` / `huggingface` (`sdxl`, via `StableDiffusionXLPipeline`)
- **Devices**: CUDA (RTX 4090 class — 24 GB; fits comfortably on 12-16 GB with offload or fp16).
- **Runtime**: `native`.
- **Demands (estimated)**: ~10-12 GB CUDA at fp16 (3.5B UNet + dual text encoders + VAE).
- **License**: OpenRAIL++ (`svai`).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-generation
    driver: huggingface
    architecture: sdxl
    model: stabilityai/stable-diffusion-xl-base-1.0
    device: cuda
    max_concurrent_count: 1
    action:
      prompt: ${input.prompt as text}
      negative_prompt: ${input.negative_prompt as text}
      width: ${input.width as integer | 1024}
      height: ${input.height as integer | 1024}
      seed: ${input.seed as integer}
      params:
        inference_steps: ${input.inference_steps as integer | 30}
        guidance_scale: ${input.guidance_scale as number | 7.5}
  ```

### Hunyuan-Image

Tencent's HunyuanDiT family — a multilingual (English + Chinese) DiT text-to-image model with adaptive projected-mix guidance. Pick it for a free alternative to FLUX with strong Chinese prompt understanding.

- **Checkpoints**: `tencent/HunyuanDiT`, `tencent/HunyuanImage-2.1`
- **Format / Driver**: `safetensors` / `huggingface` (`hunyuan-image`)
- **Devices**: CUDA (RTX 4090 class — 24 GB, fits comfortably at bf16 without offload).
- **Runtime**: `native`.
- **Demands (estimated)**: ~14-18 GB CUDA at bf16 (DiT + multilingual text encoders + VAE).
- **License**: Tencent HunyuanDiT Community License (`tencent-license`) — commercial use permitted with MAU cap.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-generation
    driver: huggingface
    architecture: hunyuan-image
    model: tencent/HunyuanDiT
    device: cuda
    max_concurrent_count: 1
    action:
      prompt: ${input.prompt as text}
      negative_prompt: ${input.negative_prompt as text}
      width: ${input.width as integer | 1024}
      height: ${input.height as integer | 1024}
      seed: ${input.seed as integer}
      params:
        inference_steps: ${input.inference_steps as integer | 50}
        distilled_guidance_scale: ${input.distilled_guidance_scale as number | 3.25}
  ```

### Ming-Image

inclusionAI's design-oriented DiT with two presets: `design` for hero visuals / UI drafts / web layouts (supports generate + edit) and `layer` for multi-layer compositing. Pick it when you want 2K+ typographic/layout-aware outputs rather than general photorealism.

- **Checkpoints**: `inclusionAI/Ming-Lite-Image` (preset-selected: `Ming-Image-0.2-Design`, `Ming-Image-0.2-Layer`)
- **Format / Driver**: `safetensors` / `custom` (`ming-image`)
- **Devices**: CUDA (RTX 4090 class — 24 GB with `cpu_offload: true` for the 6B transformer at bf16).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~12 GB CUDA at bf16 (6B transformer + processor); increases with 2048×2048 target resolutions.
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-generation
    driver: custom
    family: ming-image
    preset: design
    device: cuda
    attn_implementation: eager
    cpu_offload: true
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      method: generate
      prompt: ${input.prompt as text}
      width: ${input.width as integer | 2048}
      height: ${input.height as integer | 2048}
      seed: ${input.seed as integer}
      params:
        inference_steps: ${input.inference_steps as integer | 12}
        guidance_scale: ${input.guidance_scale as number | 1.0}
  ```
