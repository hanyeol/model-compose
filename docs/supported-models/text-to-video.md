# `text-to-video`

Generate a short video clip from a text prompt. Custom families: `wan`, `minimax-h3`, `pi-h3`. **Every family here requires `runtime: virtualenv`**.

---

### Wan 2.2

Alibaba's 2.2-generation video DiT (T2V-A14B and the smaller TI2V-5B dual text+image variant) from the Wan-Video repository. Pick it when you want the open-weights DiT with the strongest community quantization ecosystem (GGUF, FP8, NF4) — the 24 GB recipe requires `offload_model` + `t5_cpu` + `convert_model_dtype` together.

- **Checkpoints**: `Wan-AI/Wan2.2-T2V-A14B`, `Wan-AI/Wan2.2-TI2V-5B`
- **Format / Driver**: `safetensors` / `custom` (`wan`, Wan-Video/Wan2.2)
- **Devices**: CUDA (RTX 4090 — 24 GB with the offload recipe) up to H200.
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~30-60 GB CUDA at bf16 for A14B; the 24 GB recipe with `cpu_offload: true` keeps it inside a single RTX 4090. TI2V-5B is roughly half.
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-video
    driver: custom
    family: wan
    preset: t2v-a14b
    model: Wan-AI/Wan2.2-T2V-A14B
    device: cuda
    runtime: virtualenv
    cpu_offload: true   # 24 GB recipe: enables offload_model + t5_cpu + convert_model_dtype together
    max_concurrent_count: 1
    action:
      prompt: ${input.prompt}
      negative_prompt: ${input.negative_prompt}
      width: ${input.width as integer | 1280}
      height: ${input.height as integer | 720}
      frame_rate: ${input.frame_rate as integer | 24}
      seed: ${input.seed as integer}
      params:
        num_frames: ${input.num_frames as integer | 81}
        inference_steps: ${input.inference_steps as integer | 50}
        guidance_scale: ${input.guidance_scale as number | 5.0}
        shift: ${input.shift as number | 5.0}
  ```

---

### MiniMax-H3

MiniMax's 33B Omni-Transformer DiT that generates video with native stereo audio from a single prompt. Pick it when you want the end-to-end A/V model (not video + separate TTS) — the `-turbo` LoRA from LightX2V cuts 50 steps down to 9, and `backend: sol` activates Sol-Attn sparse attention on Blackwell SM120 (RTX 5090 / RTX PRO 6000).

- **Checkpoints**: `MiniMaxAI/MiniMax-H3` (plus `lightx2v/Minimax-h3-Turbo` for distilled few-step LoRAs)
- **Format / Driver**: `safetensors` / `custom` (`minimax-h3`)
- **Devices**: CUDA (RTX 4090). `backend: sol` requires Blackwell SM120.
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~70 GB CUDA at bf16 across base transformer + Qwen3-VL text encoder + VAE + audio VAE. `cpu_offload: true` is required on single-GPU hosts.
- **License**: `other`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-video
    driver: custom
    family: minimax-h3
    model: MiniMaxAI/MiniMax-H3
    device: cuda
    # backend: sol   # Blackwell SM120 only (RTX 5090 / RTX PRO 6000)
    cpu_offload: true
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      prompt: ${input.prompt}
      negative_prompt: ${input.negative_prompt}
      width: ${input.width as integer | 1280}
      height: ${input.height as integer | 720}
      frame_rate: ${input.frame_rate as integer | 24}
      seed: ${input.seed as integer}
      params:
        num_frames: ${input.num_frames as integer | 96}
        inference_steps: ${input.inference_steps as integer | 50}
        guidance_scale: ${input.guidance_scale as number | 5.0}
  ```

---

### Pi-H3

LakonLab's 2/4-step distillation of MiniMax-H3 — pairs pi-Flow v2 few-step sampling with DWD (Decoding Without a Decoder) so the final denoising step predicts pixels directly and skips the video VAE. Pick it when you want MiniMax-H3 quality but can only afford a handful of denoising steps.

- **Checkpoints**: base `multimodalart/MiniMax-H3-Pruned` (~40 % smaller than the 70 GB release), distillation adapter `Lakonik/pi-H3`
- **Format / Driver**: `safetensors` / `custom` (`pi-h3`)
- **Devices**: CUDA (RTX 4090 with `cpu_offload: true`; FP8 reference run is Blackwell B200 / H200).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: similar to MiniMax-H3 (~70 GB total, lower with the pruned base) — `cpu_offload: true` keeps it on a single 24 GB GPU.
- **License**: `other`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-video
    driver: custom
    family: pi-h3
    device: cuda
    step_count: 4         # 2 fastest, 4 recommended
    dwd: true             # skip video VAE on final step
    distillation: Lakonik/pi-H3
    cpu_offload: true
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      prompt: ${input.prompt}
      width: ${input.width as integer | 1344}
      height: ${input.height as integer | 768}
      frame_rate: ${input.frame_rate as integer | 24}
      seed: ${input.seed as integer}
      params:
        num_frames: ${input.num_frames as integer | 128}
  ```
