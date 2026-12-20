# image-edge-detection

Produce an edge / soft-edge / line-art map from an image, intended primarily as a ControlNet conditioning input. All three families are ControlNet annotators bundled by `lllyasviel/Annotators`, so pick by the look you want in the generated image rather than by accuracy on a benchmark.

### HED

Holistically-Nested Edge Detection — the classic VGG-based deep edge detector (Xie & Tu, ICCV 2015) in the form repackaged by ControlNet. Produces soft, continuous edges and is the default for ControlNet HED / softedge conditioning. The weights file in `lllyasviel/Annotators` is ~56 MB.

- **Checkpoints**: `lllyasviel/Annotators` → `ControlNetHED.pth`
- **Format / Driver**: `pth` / `custom` (`hed`)
- **Devices**: CPU / CUDA (RTX 4090 class).
- **Runtime**: `native`
- **Demands (estimated)**: `cpu`/`cuda: ~0.3GB`.
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-edge-detection
    driver: custom
    family: hed
    model:
      provider: huggingface
      repository: lllyasviel/Annotators
      filename: ControlNetHED.pth
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
  ```

### PiDiNet

Pixel Difference Network (Su et al., ICCV 2021) — a very small (~2 MB) edge detector that produces soft-edge maps comparable to HED at a fraction of the weights. The entry uses the Table 5 variant distributed with ControlNet. Good first choice when HED feels heavy or when running on CPU.

- **Checkpoints**: `lllyasviel/Annotators` → `table5_pidinet.pth`
- **Format / Driver**: `pth` / `custom` (`pidinet`)
- **Devices**: CPU / CUDA (RTX 4090 class). Comfortable on CPU.
- **Runtime**: `native`
- **Demands (estimated)**: `cpu`/`cuda: ~0.1GB`.
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-edge-detection
    driver: custom
    family: pidinet
    model:
      provider: huggingface
      repository: lllyasviel/Annotators
      filename: table5_pidinet.pth
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
  ```

### Lineart

A ResNet-9 U-Net generator from the Anime2Sketch family, bundled by ControlNet 1.1. Produces sketch-style line extractions rather than continuous edges — the output is pre-inverted (bright lines on dark background) to match the ControlNet lineart convention. Select `realistic` (detailed, default) or `coarse` (simplified) via the `variant` field.

- **Checkpoints**: `lllyasviel/Annotators` → `sk_model.pth` (realistic) / `sk_model2.pth` (coarse)
- **Format / Driver**: `pth` / `custom` (`lineart`)
- **Devices**: CPU / CUDA (RTX 4090 class).
- **Runtime**: `native`
- **Demands (estimated)**: `cpu`/`cuda: ~0.2GB`.
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: image-edge-detection
    driver: custom
    family: lineart
    variant: realistic   # or 'coarse' to load sk_model2.pth
    model: lllyasviel/Annotators
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
  ```
