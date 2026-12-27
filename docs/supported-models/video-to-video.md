# `video-to-video`

Transform an existing video with a prompt, a reference image/character, or a driving clip — covering restyling (AnimateDiff), character pose retargeting (Wan-Animate), and reference-conditioned ref2va (MiniMax-H3). HF architecture: `animatediff`. Custom families: `wan` (Wan-Animate), `minimax-h3`. AnimateDiff runs on the native HF diffusers path; **Wan-Animate and MiniMax-H3 both require `runtime: virtualenv`**.

---

### AnimateDiff

A motion adapter on top of an SD 1.5 base, with IP-Adapter supplying the reference-image identity. This is a 3-module composite — base UNet + motion adapter + IP-Adapter — tuned for style transfer over an existing clip while preserving its motion. Pick it when you want restyling of an existing video on a single 24 GB card without leaving the HF diffusers path.

- **Checkpoints**: base `SG161222/Realistic_Vision_V5.1_noVAE` + motion `guoyww/animatediff-motion-adapter-v1-5-3` + IP-Adapter `h94/IP-Adapter` (`models/ip-adapter_sd15.bin`)
- **Format / Driver**: `safetensors` / `huggingface` (`animatediff`)
- **Devices**: CUDA (RTX 4090 — 24 GB).
- **Runtime**: `native`.
- **Demands (estimated)**: ~10-14 GB CUDA at fp16 for the SD 1.5 base + motion adapter + IP-Adapter combination; grows with `num_frames`, which is why the `free_noise` chunking block below is needed beyond the motion module's 16-frame window.
- **License**: `mit` (base/motion) · `openrail` (IP-Adapter).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: video-to-video
    driver: huggingface
    architecture: animatediff
    device: cuda
    model: SG161222/Realistic_Vision_V5.1_noVAE
    motion_adapter:
      provider: huggingface
      repository: guoyww/animatediff-motion-adapter-v1-5-3
    ip_adapter:
      provider: huggingface
      repository: h94/IP-Adapter
      checkpoint: models/ip-adapter_sd15.bin
    max_concurrent_count: 1
    action:
      video: ${input.video as video}
      prompt: ${input.prompt}
      negative_prompt: ${input.negative_prompt | "bad quality, worst quality, low resolution"}
      reference_image: ${input.reference_image as image}
      width: ${input.width as integer | 512}
      height: ${input.height as integer | 512}
      frame_rate: ${input.frame_rate as integer}
      seed: ${input.seed as integer}
      params:
        num_frames: ${input.num_frames as integer | 32}
        inference_steps: ${input.inference_steps as integer | 25}
        guidance_scale: ${input.guidance_scale as number | 7.5}
        denoise_strength: ${input.denoise_strength as number | 0.5}
        ip_adapter_scale: ${input.ip_adapter_scale as number | 0.6}
        free_noise:
          context_length: ${input.context_length as integer | 16}
          context_stride: ${input.context_stride as integer | 4}
          weighting_scheme: ${input.weighting_scheme | "pyramid"}
  ```

---

### Wan-Animate 14B

Alibaba's Wan 2.2 Animate — a 14B DiT variant that retargets the pose extracted from a driving clip onto a reference character image. Ships with ONNX preprocessors (ViTPose + YOLOv10) that are required, plus optional SAM2 for character replacement and FLUX.1-Kontext for pose editing. Pick it for character pose retargeting rather than generic style restyling.

- **Checkpoints**: `Wan-AI/Wan2.2-Animate-14B` + preprocessors `pose2d/vitpose_h_wholebody.onnx`, `det/yolov10m.onnx` (required); `sam2/sam2_hiera_large.pt`, `black-forest-labs/FLUX.1-Kontext-dev` (optional)
- **Format / Driver**: `safetensors` · `onnx` · `pt` / `custom` (`wan`, preset `animate-14b`)
- **Devices**: CUDA (RTX 4090 — 24 GB with the offload recipe) up to H200.
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~30-60 GB CUDA at bf16 for the full pipeline; the 24 GB recipe with `cpu_offload: true` requires `offload_model` + `t5_cpu` + `convert_model_dtype` on together. Disable on H100-class boards where the full pipeline fits.
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: video-to-video
    driver: custom
    family: wan
    preset: animate-14b
    model: Wan-AI/Wan2.2-Animate-14B
    device: cuda
    pose2d_model:
      provider: huggingface
      repository: Wan-AI/Wan2.2-Animate-14B
      filename: process_checkpoint/pose2d/vitpose_h_wholebody.onnx
    det_model:
      provider: huggingface
      repository: Wan-AI/Wan2.2-Animate-14B
      filename: process_checkpoint/det/yolov10m.onnx
    # Uncomment for character replacement (replace_flag: true)
    # sam2_model:
    #   provider: huggingface
    #   repository: Wan-AI/Wan2.2-Animate-14B
    #   filename: process_checkpoint/sam2/sam2_hiera_large.pt
    cpu_offload: true   # 24 GB recipe: offload_model + t5_cpu + convert_model_dtype together
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      video: ${input.video as video}
      reference_image: ${input.reference_image as image}
      prompt: ${input.prompt}
      negative_prompt: ${input.negative_prompt}
      width: ${input.width as integer}
      height: ${input.height as integer}
      frame_rate: ${input.frame_rate as integer | 24}
      seed: ${input.seed as integer}
      params:
        clip_len: ${input.clip_len as integer | 77}
        inference_steps: ${input.inference_steps as integer | 20}
        guidance_scale: ${input.guidance_scale as number | 1.0}
        shift: ${input.shift as number | 5.0}
        preprocess_fps: ${input.preprocess_fps as integer | 30}
        retarget_flag: ${input.retarget_flag as boolean | false}
  ```

---

### MiniMax-H3 (ref2va)

MiniMax's 33B Omni-Transformer in its ref2va workflow: prompt + reference images + reference audio + optional driving video, with the prompt labelling attachments via `<Picture N>`, `<Audio N>`, `<Video N>`. Upstream caps 3 videos, 9 reference images, 3 reference audio clips per call. `backend: sol` activates Sol-Attn on Blackwell SM120.

- **Checkpoints**: `MiniMaxAI/MiniMax-H3`
- **Format / Driver**: `safetensors` / `custom` (`minimax-h3`)
- **Devices**: CUDA (RTX 4090). `backend: sol` requires Blackwell SM120 (RTX 5090 / RTX PRO 6000).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~70 GB CUDA at bf16 total across base transformer + Qwen3-VL text encoder + VAE + audio VAE. `cpu_offload: true` is required on single-GPU hosts.
- **License**: `other`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: video-to-video
    driver: custom
    family: minimax-h3
    model: MiniMaxAI/MiniMax-H3
    device: cuda
    # backend: sol   # Blackwell SM120 only (RTX 5090 / RTX PRO 6000)
    cpu_offload: true
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      video: ${input.video as video}
      reference_image: ${input.reference_image as image}
      reference_audio: ${input.reference_audio as audio}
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
