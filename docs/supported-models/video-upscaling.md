# `video-upscaling`

Upscale an existing video clip to a higher resolution, preserving its playback duration and frame rate when the action doesn't override them. Custom families: `real-esrgan`, `seedvr2`. Each family decodes the input clip (or an upstream `frames` sequence) into PIL frames, applies its upscaler, and re-encodes the result as a fragmented MP4 `VideoStreamResource`.

---

### Real-ESRGAN

GAN upscaler from Xintao Wang's group (RRDBNet backbone with higher-order degradation modelling), applied one frame at a time to the input clip. Pick it when the source footage is noisy/compressed and you want cheap, deterministic super-resolution without temporal diffusion overhead — it won't add new motion detail, but it also won't flicker like per-frame LDM upscalers.

- **Checkpoints**: `ai-forever/Real-ESRGAN` → `RealESRGAN_x4.pth` (also `RealESRGAN_x2.pth`, `RealESRGAN_x8.pth`)
- **Format / Driver**: `pth` / `custom` (`real-esrgan`)
- **Devices**: CUDA (RTX 4090) / CPU
- **Runtime**: `native`
- **Demands (estimated)**: ~1-2 GB VRAM at 1024px input; scales with tiling and clip length (frames are processed sequentially, so memory does not grow with `num_frames`).
- **License**: BSD-3
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: video-upscaling
    driver: custom
    family: real-esrgan
    model:
      provider: huggingface
      repository: ai-forever/Real-ESRGAN
      filename: RealESRGAN_x4.pth
    scale: 4
    device: cuda
    max_concurrent_count: 1
    action:
      video: ${input.video as video}
      frame_rate: ${input.frame_rate as integer}   # optional — inherits source fps when unset
      params:
        num_frames: ${input.num_frames as integer}
        tile_size: 192
        tile_pad_size: 24
  ```

---

### SeedVR2

ByteDance's diffusion-based video super-resolution (CVPR 2025 / ICLR 2026). A one-step adversarial DiT + VAE that denoises batches of 4n+1 frames at once and crossfades consecutive batches with a Hann window, so it preserves temporal consistency where per-frame ESRGAN flickers. Pick it when the input has non-trivial motion and you need the output to hold still shots together. Weights are pulled from a HuggingFace mirror of the official checkpoints; the Python glue (DiT/VAE modules, VAE tiling, BlockSwap offload) comes from the `numz/ComfyUI-SeedVR2_VideoUpscaler` wrapper and is installed on first run.

- **Checkpoints**: `numz/SeedVR2_comfyUI` — `seedvr2_ema_3b_fp8_e4m3fn.safetensors` (3B, ~3.4 GB, default), `seedvr2_ema_3b_fp16.safetensors` (3B, ~6.8 GB), `seedvr2_ema_7b_fp8_e4m3fn.safetensors` / `seedvr2_ema_7b_fp16.safetensors` / `seedvr2_ema_7b_sharp_fp16.safetensors` (7B). Shared VAE: `ema_vae_fp16.safetensors`.
- **Format / Driver**: `safetensors` / `custom` (`seedvr2`)
- **Devices**: CUDA. 3B FP8 + VAE tiling + BlockSwap fits ~12-16 GB; 3B FP16 fits ~20-24 GB; 7B FP16 targets A100/H100.
- **Runtime**: `native` (the wrapper source is installed by the driver on first use; no isolated virtualenv required).
- **Demands (estimated)**: `cuda: ~12GB` (3B FP8, batch_size=5, resolution=1080) up to `cuda: ~40GB` (7B FP16, batch_size=9). Scales with `batch_size × resolution`; enabling `vae_tile_size` and `block_swap` lowers the peak.
- **License**: `Apache-2.0` (model and wrapper code).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: video-upscaling
    driver: custom
    family: seedvr2
    model:
      provider: huggingface
      repository: numz/SeedVR2_comfyUI
      filename: seedvr2_ema_3b_fp8_e4m3fn.safetensors
    variant: 3b
    vae: ema_vae_fp16.safetensors
    attention_backend: sdpa          # sdpa | flash_attn_2 | flash_attn_3 | sageattn_2 | sageattn_3
    # block_swap: 8                  # offload N DiT blocks to block_swap_device to lower VRAM
    # block_swap_device: cpu
    # vae_tile_size: 1024            # enables tiled VAE encode/decode when set
    device: cuda
    max_concurrent_count: 1
    action:
      video: ${input.video as video}
      frame_rate: ${input.frame_rate as integer}
      params:
        resolution: ${input.resolution as integer | 1080}  # shortest-edge target
        batch_size: 5                                      # must be 4n+1 (1, 5, 9, 13, ...)
        temporal_overlap: 0                                # Hann-blend N frames between batches
        prepend_frames: 0                                  # mirror N frames to warm up context
        color_correction: lab                              # lab | wavelet | wavelet_adaptive | hsv | adain | none
        seed: ${input.seed as integer}
  ```
