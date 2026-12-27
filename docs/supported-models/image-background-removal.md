# image-background-removal

Extract the foreground from an image — producing either a soft alpha matte or an RGBA cutout. The supported families are all dedicated matting networks (not generic segmenters), with the ONNX-backed variants running CPU-only when no GPU is available.

### BiRefNet (full safetensors)

BiRefNet (Bilateral Reference) is a high-resolution dichotomous image segmentation network with a swin-style encoder and bilateral refinement decoder. The safetensors `ZhengPeng7/BiRefNet` release is the full fp32 model and gives the best matte quality in the family at ~220M parameters.

- **Checkpoints**: `ZhengPeng7/BiRefNet`
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CUDA (RTX 4090 class).
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: ~1-1.5GB` in bf16.
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-background-removal
    model: ZhengPeng7/BiRefNet
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      format: ${input.format as select/cutout,mask | cutout}
  ```

### BiRefNet Lite (ONNX)

A distilled 44M-parameter ONNX export of BiRefNet. The `custom` driver is torch-free, reads the input resolution directly from the ONNX graph (default 512×512), and applies sigmoid to the raw logits itself. Pick this when you need CPU inference or want to avoid pulling torch into the image.

- **Checkpoints**: `onnx-community/BiRefNet_lite-ONNX` → `onnx/model.onnx`
- **Format / Driver**: `onnx` / `custom` (`birefnet`)
- **Devices**: CPU / CUDA. ONNX runtime — ideal CPU-only fallback.
- **Runtime**: `native`
- **Demands (estimated)**: `cpu`/`cuda: ~0.5-1GB`.
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-background-removal
    driver: custom
    family: birefnet
    model:
      provider: huggingface
      repository: onnx-community/BiRefNet_lite-ONNX
      filename: onnx/model.onnx
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      format: ${input.format as select/cutout,mask | cutout}
  ```

### BEN2 (ONNX)

Background Erase Network 2 — a matting transformer tuned for fine hair/edge boundaries. The onnx-community fp16 export fixes input at 1024×1024 and the driver applies min/max alpha rescaling to recover a clean matte. Pick BEN2 over BiRefNet Lite when portrait/hair edges matter more than runtime cost.

- **Checkpoints**: `onnx-community/BEN2-ONNX` → `onnx/model_fp16.onnx`
- **Format / Driver**: `onnx` / `custom` (`ben2`)
- **Devices**: CPU / CUDA. ONNX runtime.
- **Runtime**: `native`
- **Demands (estimated)**: `cpu`/`cuda: ~0.5-1GB` (fp16).
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-background-removal
    driver: custom
    family: ben2
    model:
      provider: huggingface
      repository: onnx-community/BEN2-ONNX
      filename: onnx/model_fp16.onnx
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      format: ${input.format as select/cutout,mask | cutout}
  ```
