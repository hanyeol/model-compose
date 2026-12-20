# `image-to-video`

Animate a still image into a short clip, optionally guided by a prompt and a last-frame image. Custom families: `wan`, `minimax-h3`, `pi-h3`. **All three require `runtime: virtualenv`**.

---

### Wan 2.2

Alibaba's I2V variant of the Wan 2.2 DiT (`I2V-A14B` single-image conditioning, `TI2V-5B` joint text+image conditioning) from the Wan-Video repo. Pick it when you want the open-weights DiT with the strongest community quantization ecosystem — the 24 GB recipe requires `offload_model` + `t5_cpu` + `convert_model_dtype` together.

- **Checkpoints**: `Wan-AI/Wan2.2-I2V-A14B`, `Wan-AI/Wan2.2-TI2V-5B`
- **Format / Driver**: `safetensors` / `custom` (`wan`, Wan-Video/Wan2.2)
- **Devices**: CUDA (RTX 4090 — 24 GB with the offload recipe) up to H200.
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~30-60 GB CUDA at bf16 for I2V-A14B; the 24 GB recipe with `cpu_offload: true` keeps it inside a single RTX 4090. TI2V-5B is roughly half.
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-video
    driver: custom
    family: wan
    preset: i2v-a14b
    model: Wan-AI/Wan2.2-I2V-A14B
    device: cuda
    runtime: virtualenv
    cpu_offload: true   # 24 GB recipe: enables offload_model + t5_cpu + convert_model_dtype together
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      prompt: ${input.prompt}
      negative_prompt: ${input.negative_prompt}
      width: ${input.width as integer}
      height: ${input.height as integer}
      frame_rate: ${input.frame_rate as integer | 24}
      seed: ${input.seed as integer}
      params:
        num_frames: ${input.num_frames as integer | 81}
        inference_steps: ${input.inference_steps as integer | 40}
        guidance_scale: ${input.guidance_scale as number | 5.0}
        shift: ${input.shift as number | 5.0}
  ```

---

### MiniMax-H3

MiniMax's 33B Omni-Transformer in its I2V / fl2va (first + optional last frame → video + audio) workflow. Pick it when you want end-to-end animated video with native stereo audio from a reference frame; set `last_image` to interpolate between two keyframes. `backend: sol` activates Sol-Attn on Blackwell SM120.

- **Checkpoints**: `MiniMaxAI/MiniMax-H3`
- **Format / Driver**: `safetensors` / `custom` (`minimax-h3`)
- **Devices**: CUDA (RTX 4090). `backend: sol` requires Blackwell SM120 (RTX 5090 / RTX PRO 6000).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~70 GB CUDA at bf16 total (base transformer + Qwen3-VL text encoder + VAE + audio VAE). `cpu_offload: true` is required on single-GPU hosts.
- **License**: `other`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-video
    driver: custom
    family: minimax-h3
    model: MiniMaxAI/MiniMax-H3
    device: cuda
    # backend: sol   # Blackwell SM120 only (RTX 5090 / RTX PRO 6000)
    cpu_offload: true
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      image: ${input.image as image}
      last_image: ${input.last_image as image}   # optional — enables fl2va keyframe interpolation
      prompt: ${input.prompt}
      negative_prompt: ${input.negative_prompt}
      width: ${input.width as integer}
      height: ${input.height as integer}
      frame_rate: ${input.frame_rate as integer | 24}
      seed: ${input.seed as integer}
      params:
        num_frames: ${input.num_frames as integer | 124}
        inference_steps: ${input.inference_steps as integer | 50}
        guidance_scale: ${input.guidance_scale as number | 1.0}
  ```

---

### Pi-H3

LakonLab's 2/4-step distillation of MiniMax-H3 adapted for I2V and fl2va, pairing pi-Flow v2 few-step sampling with DWD so the last step emits pixels directly and bypasses the video VAE. Pick it when you need MiniMax-H3-class I2V output in a handful of denoising steps.

- **Checkpoints**: base `multimodalart/MiniMax-H3-Pruned`, distillation adapter `Lakonik/pi-H3`
- **Format / Driver**: `safetensors` / `custom` (`pi-h3`)
- **Devices**: CUDA (RTX 4090 with `cpu_offload: true`; FP8 reference run is Blackwell B200 / H200).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: similar footprint to MiniMax-H3 (~70 GB at bf16, lower with the pruned base) — `cpu_offload: true` keeps it on a single 24 GB GPU.
- **License**: `other`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-to-video
    driver: custom
    family: pi-h3
    device: cuda
    step_count: 4         # 2 fastest, 4 recommended
    dwd: true             # skip video VAE on final step
    cpu_offload: true
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      image: ${input.image as image}
      last_image: ${input.last_image as image}   # optional — enables fl2va interpolation
      prompt: ${input.prompt}
      width: ${input.width as integer}
      height: ${input.height as integer}
      frame_rate: ${input.frame_rate as integer | 24}
      seed: ${input.seed as integer}
      params:
        num_frames: ${input.num_frames as integer | 128}
  ```
