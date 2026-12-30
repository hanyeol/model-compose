# SwinIR Image Upscaling Model Task Example

This example demonstrates image restoration with the SwinIR (Swin Transformer for Image Restoration) family in model-compose. The same backbone handles super-resolution, denoising, and JPEG-artifact removal — the task you want is selected per request.

## Overview

SwinIR (Liang et al., ICCVW 2021) is a Swin Transformer applied to pixel-level restoration. Compared to the RRDB-based upscalers (`esrgan`, `real-esrgan`):

1. **Window-based attention** — captures long-range dependencies instead of only local convolution context
2. **Multi-task backbone** — one architecture, trained checkpoints for real-world SR, classical SR, denoising, and JPEG artifact removal
3. **Strong on thin structures** — text, hair, grids where GAN-based upscalers can hallucinate

For a GAN-sharpened result on noisy real-world input, Real-ESRGAN usually looks crisper; SwinIR is the choice when you want fewer hallucinations.

## Preparation

### Checkpoint Not Bundled

This family does **not** auto-download a default checkpoint. Pick the file that matches the task + scale you want from the official release:

- Releases: https://github.com/JingyunLiang/SwinIR/releases
- Real-world x4: `003_realSR_BSRGAN_DFO_s64w8_SwinIR-L_x4_GAN.pth`
- Classical x2: `001_classicalSR_DF2K_s64w8_SwinIR-M_x2.pth`
- Grayscale denoising (sigma 25): `005_colorDN_DFWB_s128w8_SwinIR-M_noise25.pth`

The filename encodes the configuration — `SwinIR-L` is the real-world large variant, `_x4_` is the upscale factor. Set the component's `variant` and `scale` to match.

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

## Variants

`variant` on the component selects the architecture — pick the one that matches the checkpoint:

| Variant            | What it does                              | Typical `scale` |
|--------------------|-------------------------------------------|-----------------|
| `real-sr-medium`   | Real-world super-resolution (SwinIR-M)    | 2, 3, 4         |
| `real-sr-large`    | Real-world super-resolution (SwinIR-L)    | 4               |
| `classical-sr`     | Bicubic-degraded super-resolution         | 2, 3, 4, 8      |
| `lightweight-sr`   | Classical SR with a smaller backbone      | 2, 3, 4         |
| `color-dn`         | Color denoising                           | 1               |
| `gray-dn`          | Grayscale denoising                       | 1               |
| `color-jpeg-car`   | Color JPEG compression-artifact removal   | 1               |
| `jpeg-car`         | Grayscale JPEG compression-artifact removal | 1             |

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
  variant: classical-sr
  scale: 2
  model:
    provider: local
    path: ./001_classicalSR_DF2K_s64w8_SwinIR-M_x2.pth
action:
  image: ${input.image as image}
```

## Troubleshooting

1. **File not found at load**: Verify `model.path` resolves from the working directory where `model-compose up` ran
2. **state_dict shape mismatch**: `variant` and `scale` must match the checkpoint's architecture and upscale factor
3. **Out of memory on large input**: Lower `tile_size`, or downsample input first
4. **Output looks blurry**: On real-world photos, GAN-trained Real-ESRGAN typically looks sharper; SwinIR errs on the side of fewer hallucinations
