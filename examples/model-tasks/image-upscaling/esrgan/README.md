# ESRGAN Image Upscaling Model Task Example

This example demonstrates image upscaling using the original ESRGAN (RRDB-Net) model via model-compose's image-upscaling task. ESRGAN is the predecessor of Real-ESRGAN and is best suited for clean input sources.

## Overview

ESRGAN (Enhanced Super-Resolution GAN) by Wang et al. (ECCVW 2018) introduced the RRDB (Residual-in-Residual Dense Block) backbone that remains the architecture underneath Real-ESRGAN. The original model was trained on a clean degradation pipeline and shines on:

1. **Clean studio photography** — no compression artifacts
2. **Rendered frames** — game captures, 3D renders, UI screenshots
3. **High-bitrate video stills**

For noisy, compressed, or real-world inputs use the `real-esrgan` sibling example — it retrains the same RRDB backbone with synthetic degradations that cover JPEG artifacts, sensor noise, and blur.

## Preparation

### Checkpoint Not Bundled

This family does **not** auto-download a default checkpoint. The canonical ESRGAN weights are published by the original authors:

- **File**: `RRDB_ESRGAN_x4.pth`
- **Source**: https://github.com/xinntao/ESRGAN/releases
- **Alternative**: `RRDB_PSNR_x4.pth` — PSNR-oriented checkpoint; smoother but less perceptually sharp

Download the file to this directory (or anywhere) and either:

- point `model.path` at the local file (as in the bundled YAML), or
- host it on a HuggingFace repo and switch to `provider: huggingface` + `repository` + `filename`

### Prerequisites

- model-compose installed and available in your PATH
- Python environment with torch, torchvision, basicsr, PIL (automatically managed)
- Downloaded ESRGAN checkpoint (see above)

## How to Run

1. **Place the checkpoint** next to `model-compose.yml`:
   ```bash
   # Example: using the original release
   wget https://github.com/xinntao/ESRGAN/releases/download/v0.0/RRDB_ESRGAN_x4.pth
   ```

2. **Start the service:**
   ```bash
   model-compose up
   ```

3. **Run the workflow:**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg"
   ```

   **Using Web UI:** open http://localhost:8081, upload an image, click "Run Workflow".

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/low-resolution-image.jpg"}'
   ```

## Component Details

- **Architecture**: RRDB-Net (23 residual-in-residual dense blocks, 64 base features)
- **Scale**: 4x (match this to the checkpoint — x2 and x8 variants exist and require changing `scale`)
- **Input/Output**: RGB images at any resolution; output size = `scale * input`

## Customization

### Tile-Based Processing

Large inputs exceed GPU memory. Enable tiling to cap peak VRAM:

```yaml
action:
  image: ${input.image as image}
  params:
    tile_size: 512       # 0 = process whole image at once
    tile_pad_size: 10    # reflect padding per tile to hide seams
```

### Half Precision

Halve GPU memory and roughly double throughput on CUDA with little visible quality loss:

```yaml
action:
  image: ${input.image as image}
  params:
    half_precision: true
```

### Different Scale Factors

Use the 2x weights by matching the component's `scale` field to the checkpoint:

```yaml
component:
  model:
    provider: local
    path: ./RRDB_ESRGAN_x2.pth
  scale: 2
```

A mismatch between `scale` and the checkpoint will fail at load time with a `state_dict` shape error.

## Troubleshooting

1. **File not found at load**: Verify `model.path` resolves from the directory where you ran `model-compose up`
2. **Out of memory**: Lower `tile_size`, enable `half_precision`, or downsample input first
3. **state_dict shape mismatch**: `scale` must match the checkpoint (x2 vs x4 vs x8)
4. **Compressed JPEGs look worse after upscaling**: Switch to the `real-esrgan` sibling example — ESRGAN amplifies artifacts that Real-ESRGAN was explicitly trained to suppress
