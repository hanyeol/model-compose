# `lip-sync`

Re-sync the mouth movements of a face video to a driving audio clip. Custom families: `wav2lip`, `musetalk`, `latentsync`. **All three require `runtime: virtualenv`**.

---

### Wav2Lip

The classic 2020 GAN-based lip-sync model (Rudrabha/Wav2Lip), packaged here against the Easy-Wav2Lip release of the `.pth` checkpoints. Pick it when you want the fastest, lightest lip-sync baseline — small checkpoint, runs on modest VRAM, with `wav2lip-gan` producing sharper faces and `wav2lip` giving a smoother accuracy-tuned mouth shape.

- **Checkpoints**: per-preset Easy-Wav2Lip releases (`wav2lip` → `Wav2Lip.pth`, `wav2lip-gan` → `Wav2Lip_GAN.pth`; auto-downloaded).
- **Format / Driver**: `pth` / `custom` (`wav2lip`)
- **Devices**: CUDA (RTX 4090).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~4-6 GB CUDA at fp16.
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: lip-sync
    driver: custom
    family: wav2lip
    preset: wav2lip-gan   # or `wav2lip` for the accuracy-tuned variant
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      video: ${input.video as video}
      audio: ${input.audio as audio}
      params:
        face_crop_scale: ${input.face_crop_scale as number | 0.1}
        resize_factor: ${input.resize_factor as integer | 1}
        face_smoothing: ${input.face_smoothing as boolean | true}
  ```

---

### MuseTalk

Tencent's real-time lip-sync model operating in the SD latent space — `v1` exposes `bbox_shift` for manual mouth region tuning, `v15` renders at 256×256 with parsing-based blending for cleaner face borders. Pick it when you need higher quality than Wav2Lip but still want sub-second-per-frame throughput.

- **Checkpoints**: `TMElyralab/MuseTalk` (preset subfolders: `v1` → `musetalk/*`, `v15` → `musetalkV15/*`).
- **Format / Driver**: `safetensors` / `custom` (`musetalk`)
- **Devices**: CUDA (RTX 4090).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~6-8 GB CUDA at fp16.
- **License**: `mit`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: lip-sync
    driver: custom
    family: musetalk
    preset: v15   # or `v1` for the bbox_shift-tunable variant
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      video: ${input.video as video}
      audio: ${input.audio as audio}
      params:
        parsing_mode: ${input.parsing_mode | jaw}            # v15 only
        face_crop_scale: ${input.face_crop_scale as number | 0.08}  # v15 only
        bbox_shift: ${input.bbox_shift as integer | 0}       # v1 only
        generator_batch_size: ${input.generator_batch_size as integer | 8}
        use_float16: ${input.use_float16 as boolean | false}
  ```

---

### LatentSync

ByteDance's latent-diffusion U-Net lip-sync model — `1.5` renders 256×256 for lighter hardware, `1.6` renders 512×512 for higher fidelity. Pick it when you want diffusion-grade lip-sync quality and can afford ~20-50 denoising steps per clip; `enable_deepcache` trades a small quality loss for a ~2× speedup.

- **Checkpoints**: `ByteDance/LatentSync-1.5` (256×256), `ByteDance/LatentSync-1.6` (512×512).
- **Format / Driver**: `safetensors` / `custom` (`latentsync`)
- **Devices**: CUDA (RTX 4090).
- **Runtime**: `virtualenv`.
- **Demands (estimated)**: ~6-8 GB CUDA at fp16 (higher on `1.6` at 512×512).
- **License**: `apache-2.0`.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: lip-sync
    driver: custom
    family: latentsync
    preset: "1.6"   # or "1.5" for 256x256 on lighter GPUs
    max_concurrent_count: 1
    runtime: virtualenv
    action:
      video: ${input.video as video}
      audio: ${input.audio as audio}
      params:
        inference_steps: ${input.inference_steps as integer | 20}
        guidance_scale: ${input.guidance_scale as number | 1.5}
        enable_deepcache: ${input.enable_deepcache as boolean | false}
        use_float16: ${input.use_float16 as boolean | true}
  ```
