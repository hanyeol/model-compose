# MISCFilter Image Deblurring Model Task Example

This example demonstrates how to use the MISCFilter deblurring network with model-compose's built-in `image-deblurring` task, providing fast single-pass restoration for camera-shake and motion-blur photos on NVIDIA GPUs.

## Overview

1. **Single forward pass**: MISCFilter has no diffusion sampling loop, so inference is much faster than HI-Diff at similar visual quality on many scenes
2. **CUDA-only deformable kernel**: a vendored CUDA C kernel is launched through CuPy's RawKernel — no CPU or MPS fallback is possible
3. **Tiled original-resolution processing**: large images are processed in overlapping tiles and blended on the CPU
4. **Optional augmented inference** (a.k.a. TTA): 8-way D4 augmentation averages 8 passes for extra quality at ~8x cost

## Preparation

- model-compose installed and available in your PATH
- **NVIDIA GPU with CUDA 12 driver** — MISCFilter cannot run on CPU, Apple Silicon, or AMD GPUs
- CuPy for CUDA 12 (auto-installed on first run via the driver's setup requirements)
- Internet access for the first run (one archive bundles all three variants, ~180 MB)

### Variants

| Variant | Training data | Best for |
| --- | --- | --- |
| `RealBlur_J` | Real-world JPEG shots | General handheld photography — safe default |
| `RealBlur_R` | Real-world RAW checkpoint | Try when `RealBlur_J` smears detail |
| `GoPro` | Synthetic GoPro motion blur | Action / sports / fast-moving subjects |

One archive contains all three `.pth` files; select the one you want with the `variant:` field.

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
   model-compose run image-deblurring-misc-filter \
     --input '{"image": "/path/to/blurry-photo.jpg"}'
   ```

## Component Details

- **Type**: Model component with `image-deblurring` task, `custom` driver, `misc-filter` family
- **Model**: `checkpoints.zip` (all three variants) from the official MISCFilter Google Drive (MIT)
- **Architecture**: Encoder-decoder with learned deformable sampling kernels
- **Features**:
  - Tiled original-resolution restoration (default `tile_size: 768`, `tile_overlap: 96`)
  - Overlap blending methods: `linear`, `cosine`, `gaussian`, `average`
  - Optional 8-way D4 test-time augmentation

### Input Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `image` | image | — | Input image (JPEG, PNG, TIFF) |
| `tile_size` | int | `768` | Tile size; set to `0` for whole-image inference |
| `tile_overlap` | int | `96` | Overlap between tiles (must be smaller than `tile_size`) |
| `blend` | enum | `linear` | Window used to blend overlapping tiles |
| `augmented_inference` | bool | `false` | Average 8 D4 augmentations (a.k.a. TTA) — ~8x slower |

### Output Format

Single restored image at the same resolution as the input.

## System Requirements

- **GPU**: NVIDIA GPU with CUDA 12 driver (compute capability 7.0+ recommended)
- **VRAM**: 6 GB+ for `tile_size: 768`; drop to `tile_size: 512` with 4 GB
- **Disk**: ~180 MB for the shared archive

## Troubleshooting

- **CuPy ImportError**: ensure `cupy-cuda12x` installed cleanly; on first run the driver installs it automatically.
- **CUDA / NVRTC error**: confirm your CUDA Toolkit is 12.x and that `CUDA_PATH` (Windows) points to the install.
- **Weights missing**: the driver expects `<variant>.pth` inside the configured `path`. Delete the directory and rerun to re-download.
- **Out of memory**: lower `tile_size` to `512` and `tile_overlap` to `64`.

## Credits

- [MISCFilter](https://github.com/ChengxuLiu/MISCFilter) — Chengxu Liu et al., CVPR 2024 (MIT).
- Vendored, inference-only fork adapted from the ComfyUI-PhotoDeblur port.
