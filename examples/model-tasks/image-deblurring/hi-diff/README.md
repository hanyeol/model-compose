# HI-Diff Image Deblurring Model Task Example

This example demonstrates how to use the HI-Diff diffusion restorer with model-compose's built-in `image-deblurring` task, providing offline deblurring for camera-shake and motion-blur photos.

## Overview

1. **Latent-diffusion restorer**: HI-Diff runs a small Restormer backbone conditioned on a learned prior produced by a short DDPM sampling loop (16 steps for RealBlur variants, 8 for GoPro)
2. **Fully offline**: weights are pulled from the authors' Google Drive archive on first run
3. **Tiled original-resolution processing**: large images are processed in overlapping tiles and blended on the CPU to avoid VRAM pressure
4. **Optional augmented inference** (a.k.a. TTA): 8-way D4 augmentation averages 8 passes for extra quality at ~8x cost

## Preparation

- model-compose installed and available in your PATH
- A machine with at least 8 GB RAM (GPU preferred; CPU works but is much slower)
- Internet access for the first run (archive is ~90-105 MB per variant)

### Variants

| Variant | Training data | Best for |
| --- | --- | --- |
| `RealBlur_J` | Real-world JPEG shots | General handheld photography — safe default |
| `RealBlur_R` | Real-world RAW checkpoint | Try when `RealBlur_J` smears detail |
| `GoPro` | Synthetic GoPro motion blur | Action / sports / fast-moving subjects |

Pick a variant by editing `variant:` in `model-compose.yml` and replacing the archive URL with the matching one:

- `RealBlur_J`: `https://drive.usercontent.google.com/download?id=1zdAOurzjAONRmLuPmSi0nppyqT2ORIRg&export=download&confirm=t`
- `RealBlur_R`: `https://drive.usercontent.google.com/download?id=1inQwZ6SJIHYyZoQo702Mv4upjvgg3kFA&export=download&confirm=t`
- `GoPro`: `https://drive.usercontent.google.com/download?id=1cx0vCV5Z5fklnbqonZQad37vt4armEbT&export=download&confirm=t`

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```
2. Invoke the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/blurry-photo.jpg"
   ```

   **Using Web UI:**
   - Open http://localhost:8081 and upload an image.

   **Using CLI:**
   ```bash
   model-compose run image-deblurring-hi-diff \
     --input '{"image": "/path/to/blurry-photo.jpg"}'
   ```

## Component Details

- **Type**: Model component with `image-deblurring` task, `custom` driver, `hi-diff` family
- **Model**: `HI_Diff_<variant>` archive from the official HI-Diff Google Drive (Apache-2.0)
- **Architecture**: Restormer backbone + latent-encoder prior + DDPM denoiser
- **Features**:
  - Tiled original-resolution restoration (default `tile_size: 768`, `tile_overlap: 96`)
  - Overlap blending methods: `linear`, `cosine`, `gaussian`, `average`
  - Optional 8-way D4 test-time augmentation
  - Deterministic diffusion prior via `seed`

### Input Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `image` | image | — | Input image (JPEG, PNG, TIFF) |
| `tile_size` | int | `768` | Tile size; set to `0` for whole-image inference |
| `tile_overlap` | int | `96` | Overlap between tiles (must be smaller than `tile_size`) |
| `blend` | enum | `linear` | Window used to blend overlapping tiles |
| `augmented_inference` | bool | `false` | Average 8 D4 augmentations (a.k.a. TTA) — ~8x slower |
| `seed` | int | `100` | Random seed for the diffusion prior |

### Output Format

Single restored image at the same resolution as the input.

## System Requirements

- **RAM**: 8 GB minimum (16 GB+ recommended for large inputs with `augmented_inference`)
- **VRAM**: 6 GB+ GPU for `tile_size: 768`; drop to `tile_size: 512` with 4 GB
- **Disk**: ~100-200 MB per variant archive

## Troubleshooting

- **Weights missing**: the driver expects `net_g.pth`, `net_le_dm.pth`, and `net_d.pth` inside the configured `path`. Delete the directory and rerun to re-download.
- **Out of memory**: lower `tile_size` to `512` and set `tile_overlap` to `64`.
- **Non-finite output**: smaller tile size; the model is numerically unstable in fp16, so the driver forces fp32.

## Credits

- [HI-Diff](https://github.com/zhengchen1999/HI-Diff) — Zheng Chen et al., NeurIPS 2023 (Apache-2.0).
- Vendored, inference-only fork adapted from the ComfyUI-PhotoDeblur port.
