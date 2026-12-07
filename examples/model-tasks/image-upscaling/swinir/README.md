# SwinIR Image Upscaling Model Task Example

This example demonstrates image restoration with the SwinIR (Swin Transformer for Image Restoration) family in model-compose. The same backbone handles super-resolution, denoising, and JPEG-artifact removal — the task you want is selected per request.

## Overview

SwinIR (Liang et al., ICCVW 2021) is a Swin Transformer applied to pixel-level restoration. Compared to the RRDB-based upscalers (`esrgan`, `real-esrgan`):

1. **Window-based attention** — captures long-range dependencies instead of only local convolution context
2. **Multi-task backbone** — one architecture, trained checkpoints for `real_sr`, `classical_sr`, `dn` (denoising), `jpeg_car` (JPEG artifact removal)
3. **Strong on thin structures** — text, hair, grids where GAN-based upscalers can hallucinate

For a GAN-sharpened result on noisy real-world input, Real-ESRGAN usually looks crisper; SwinIR is the choice when you want fewer hallucinations.

## Preparation

### Checkpoint Not Bundled

This family does **not** auto-download a default checkpoint. Pick the file that matches the task + scale you want from the official release:

- Releases: https://github.com/JingyunLiang/SwinIR/releases
- Real-world x4: `003_realSR_BSRGAN_DFO_s64w8_SwinIR-L_x4_GAN.pth`
- Classical x2: `001_classicalSR_DF2K_s64w8_SwinIR-M_x2.pth`
- Grayscale denoising (sigma 25): `005_colorDN_DFWB_s128w8_SwinIR-M_noise25.pth`

The filename encodes the configuration — `_s64w8_` means 64-pixel training patches with window-size 8. Match the YAML's `window_size` and `scale` to those values.

### Prerequisites

- model-compose installed and available in your PATH
- Python environment with torch, torchvision, basicsr, PIL (automatically managed)
- A downloaded SwinIR checkpoint (see above)

## How to Run

1. **Place the checkpoint** next to `model-compose.yml` (or edit `model.path`):
   ```bash
   wget https://github.com/JingyunLiang/SwinIR/releases/download/v0.0/003_realSR_BSRGAN_DFO_s64w8_SwinIR-L_x4_GAN.pth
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

## Task Variants

`action.params.task` selects what the model does — the same checkpoint cannot cover multiple tasks:

| Task           | What it does                     | Typical `scale` |
|----------------|----------------------------------|-----------------|
| `real_sr`      | Real-world super-resolution      | 2, 3, 4         |
| `classical_sr` | Bicubic-degraded super-resolution| 2, 3, 4, 8      |
| `dn`           | Color/grayscale denoising        | 1               |
| `jpeg_car`     | JPEG compression-artifact removal| 1               |

For `jpeg_car`, also set `params.jpeg_quality` to the quality level the checkpoint was trained for (10, 20, 30, or 40).

## Customization

### Tile-Based Processing

High-resolution inputs exhaust GPU memory. Lower `tile_size` or set it to `0` to run the whole image:

```yaml
action:
  image: ${input.image as image}
  params:
    tile_size: 256
    tile_overlap: 32
```

### Classical x2 Upscaling

```yaml
component:
  model:
    provider: local
    path: ./001_classicalSR_DF2K_s64w8_SwinIR-M_x2.pth
  # Scale lives on the action; no `scale:` component field is needed.
action:
  image: ${input.image as image}
  params:
    task: classical_sr
    scale: 2
    window_size: 8
```

## Troubleshooting

1. **File not found at load**: Verify `model.path` resolves from the working directory where `model-compose up` ran
2. **state_dict shape mismatch**: `window_size`, `scale`, and task variant must all match the checkpoint's filename tags
3. **Out of memory on large input**: Lower `tile_size`, or downsample input first
4. **Output looks blurry**: On real-world photos, GAN-trained Real-ESRGAN typically looks sharper; SwinIR errs on the side of fewer hallucinations
