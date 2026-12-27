# `image-upscaling`

Custom families: `real-esrgan`, `esrgan`, `swinir`, `ldsr`, `hat`. All ship as single-pass restorers that take one image and emit an upscaled image; LDSR is the exception (latent diffusion, tens of steps). Pick a GAN sibling (`real-esrgan`, `esrgan`) for speed on messy real-world inputs, `swinir`/`hat` for faithful PSNR/SSIM on clean inputs, and `ldsr` when you want diffusion-grade texture at the cost of seconds-to-minutes per call.

---

### Real-ESRGAN

GAN upscaler from Xintao Wang's group built on the RRDBNet backbone with higher-order degradation modelling, so it wins on real blurry/noisy/JPEG inputs but can hallucinate detail on clean benchmarks. Default checkpoint auto-downloads; no extra setup.

- **Checkpoints**: `ai-forever/Real-ESRGAN` -> `RealESRGAN_x4.pth`
- **Format / Driver**: `pth` / `custom` (`real-esrgan`)
- **Devices**: CUDA (RTX 4090) / CPU
- **Runtime**: `native`
- **Demands (estimated)**: ~1-2 GB VRAM at 1024px input, scales with tiling
- **License**: BSD-3
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-upscaling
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
      image: ${input.image as image}
  ```

---

### ESRGAN

The original ECCV 2018 RRDBNet checkpoint (`RRDB_ESRGAN_x4.pth` from the `xinntao/ESRGAN` releases). Has no auto-download path; point `model.provider: local` at a checkpoint you fetched yourself. Lighter and sharper than Real-ESRGAN on clean inputs, but more sensitive to real-world degradations.

- **Checkpoints**: user-supplied (e.g. `RRDB_ESRGAN_x4.pth` from `xinntao/ESRGAN` releases)
- **Format / Driver**: `pth` / `custom` (`esrgan`)
- **Devices**: CUDA (RTX 4090) / CPU
- **Runtime**: `native`
- **Demands (estimated)**: ~1-2 GB VRAM; fp16 + tiling reduces further
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-upscaling
    driver: custom
    family: esrgan
    model:
      provider: local
      path: ./RRDB_ESRGAN_x4.pth
    scale: 4
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      # params:
      #   tile_size: 512
      #   tile_pad_size: 10
      #   half_precision: true
  ```

---

### SwinIR

Swin-Transformer super-resolution from `JingyunLiang/SwinIR` that wins PSNR/SSIM against ESRGAN on clean inputs via window-level self-attention. Ships no auto-download. Set `variant` to the architecture family that matches the checkpoint (`classical-sr`, `lightweight-sr`, `real-sr-medium`, `real-sr-large`, `color-dn`, `gray-dn`, `color-jpeg-car`, `jpeg-car`) and `scale` to the upscaling factor; the checkpoint file does not carry that metadata.

- **Checkpoints**: user-supplied (e.g. `003_realSR_BSRGAN_DFO_s64w8_SwinIR-L_x4_GAN.pth` from `JingyunLiang/SwinIR` releases)
- **Format / Driver**: `pth` / `custom` (`swinir`)
- **Devices**: CUDA (RTX 4090) / CPU
- **Runtime**: `native`
- **Demands (estimated)**: ~2-3 GB VRAM at 1024px input; transformer backbone is heavier per-pixel than RRDB
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-upscaling
    driver: custom
    family: swinir
    variant: real-sr-large
    scale: 4
    model:
      provider: local
      path: ./003_realSR_BSRGAN_DFO_s64w8_SwinIR-L_x4_GAN.pth
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      params:
        tile_size: 400
        tile_overlap: 32
  ```

---

### LDSR

CompVis's 4x latent-diffusion super-resolution (`CompVis/ldm-super-resolution-4x-openimages`), wrapped as `diffusers.LDMSuperResolutionPipeline`. Produces more natural textures than the GAN/transformer siblings but costs dozens of sampling steps per image; seconds-to-minutes per call on CPU. Pick it when texture quality beats latency.

- **Checkpoints**: `CompVis/ldm-super-resolution-4x-openimages`
- **Format / Driver**: `safetensors` / `custom` (`ldsr`)
- **Devices**: CUDA (RTX 4090) / CPU
- **Runtime**: `native`
- **Demands (estimated)**: ~3 GB VRAM; latency dominated by `inference_steps`
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-upscaling
    driver: custom
    family: ldsr
    model: CompVis/ldm-super-resolution-4x-openimages
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      params:
        inference_steps: ${input.inference_steps as integer | 100}
        eta: ${input.eta as number | 0.0}
        seed: ${input.seed as integer}
  ```

---

### HAT

Hybrid Attention Transformer (XPixelGroup, CVPR 2023) delivered here as the Maho ONNX export of `Real_HAT_GAN_sharper`. The driver reads scale and tile size straight from the ONNX graph (Maho export is 192x192 -> 4x). The export is fp32-only (fp16 produces NaN pixels) and CoreML is unsupported, so on Apple Silicon set `device: cpu`.

- **Checkpoints**: `MahoCommerce/Real_HAT_GAN_sharper-ONNX` -> `onnx/model.onnx`
- **Format / Driver**: `onnx` / `custom` (`hat`)
- **Devices**: CUDA (RTX 4090) / CPU. **Apple Silicon: `device: cpu` required** (CoreML unsupported)
- **Runtime**: `native`
- **Demands (estimated)**: ~2-3 GB VRAM at 192x192 tile; fp32 only
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-upscaling
    driver: custom
    family: hat
    model:
      provider: huggingface
      repository: MahoCommerce/Real_HAT_GAN_sharper-ONNX
      filename: onnx/model.onnx
    device: cuda  # cpu on Apple Silicon
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
  ```
