# image-deblurring

Recover a sharp image from motion blur, defocus, or camera-shake blur. Both supported families ship their own vendored training code and extra dependencies, so they run under `runtime: virtualenv`.

### HI-Diff

Hierarchical Integration Diffusion for image deblurring (NeurIPS 2023). A latent-diffusion restorer that conditions a small Restormer backbone on a learned diffusion prior. Each variant ships three `.pth` files (`net_g`, `net_le_dm`, `net_d`) packaged as a Google Drive archive that the driver extracts on first run; swap `variant` between `RealBlur_J`, `RealBlur_R`, and `GoPro` to match the blur type.

- **Checkpoints**: user-supplied bundle from the `zhengchen1999/HI-Diff` release (e.g. `HI_Diff_RealBlur_J` archive)
- **Format / Driver**: `ckpt` / `custom` (`hi-diff`)
- **Devices**: CUDA (RTX 4090 class).
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: ~3-5GB` at the default 768-pixel tile.
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-deblurring
    driver: custom
    family: hi-diff
    variant: RealBlur_J
    model:
      provider: local
      path: ./models/HI_Diff_RealBlur_J
    device: cuda
    runtime: virtualenv
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      params:
        tile_size: ${input.tile_size as integer | 768}
        tile_overlap: ${input.tile_overlap as integer | 96}
        blend: ${input.blend as select/linear,cosine,gaussian,average | linear}
        augmented_inference: ${input.augmented_inference as boolean | false}
        seed: ${input.seed as integer | 100}
  ```

### MISC Filter

MISCFilter (CVPR 2024) — a single-forward deblurring network built around a CUDA deformable kernel. The three variant weights (`RealBlur_J`, `RealBlur_R`, `GoPro`) share one archive and the driver picks the matching `.pth` after extraction. Requires an NVIDIA GPU plus CuPy (CUDA 12); there is no CPU or MPS fallback despite the "CPU" classification in the master matrix's traditional-filter sibling slot.

- **Checkpoints**: user-supplied bundle (MISCFilter release archive)
- **Format / Driver**: `pth` / `custom` (`misc-filter`)
- **Devices**: CUDA only (CuPy / deformable CUDA kernel).
- **Runtime**: `virtualenv`
- **Demands (estimated)**: `cuda: ~2-3GB` at the default 768-pixel tile.
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-deblurring
    driver: custom
    family: misc-filter
    variant: RealBlur_J
    model:
      provider: local
      path: ./models/MISCFilter
    device: cuda
    runtime: virtualenv
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      params:
        tile_size: ${input.tile_size as integer | 768}
        tile_overlap: ${input.tile_overlap as integer | 96}
        blend: ${input.blend as select/linear,cosine,gaussian,average | linear}
        augmented_inference: ${input.augmented_inference as boolean | false}
  ```
