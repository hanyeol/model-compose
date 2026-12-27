# depth-estimation

Produce a monocular depth map from a single image — useful as a ControlNet conditioning input, as a cue for 3D lifting / novel view synthesis, or as an intermediate feature for scene understanding. Output is a single-channel image.

### Depth Anything V2

A ViT-based monocular depth estimator distilled from a large pseudo-labelled corpus. V2 is markedly sharper than V1 at thin structures and transparent surfaces, and the Small variant is fast enough for CPU use. The default pick when you need a ControlNet-ready depth map or a general-purpose depth cue.

- **Checkpoints**: `depth-anything/Depth-Anything-V2-Small-hf`, `depth-anything/Depth-Anything-V2-Base-hf`, `depth-anything/Depth-Anything-V2-Large-hf`
- **Format / Driver**: `safetensors` / `huggingface` (`depth-anything`)
- **Devices**: CPU / CUDA (RTX 4090 class). Small variant comfortable on CPU.
- **Runtime**: `native`
- **Demands (estimated)**: `cpu`/`cuda: ~0.2GB` (Small) to `~1.5GB` (Large) in bf16.
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: depth-estimation
    driver: huggingface
    architecture: depth-anything
    model: depth-anything/Depth-Anything-V2-Small-hf
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      # invert: true   # uncomment for ControlNet depth that expects farther=brighter
  ```

### DPT

Intel's Dense Prediction Transformer — a ViT encoder with a convolutional decoder trained on MiDaS mixed-dataset depth. Older than Depth Anything V2 but still a strong baseline; `dpt-hybrid-midas` keeps a lighter CNN front-end and the MIT-licensed weights are useful when Apache-only isn't required.

- **Checkpoints**: `Intel/dpt-large`, `Intel/dpt-hybrid-midas`
- **Format / Driver**: `safetensors` / `huggingface` (`dpt`)
- **Devices**: CPU / CUDA (RTX 4090 class).
- **Runtime**: `native`
- **Demands (estimated)**: `cpu`/`cuda: ~1.5GB` in bf16 (342M params).
- **License**: apache-2.0 / mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: depth-estimation
    driver: huggingface
    architecture: dpt
    model: Intel/dpt-large
    device: cuda
    max_concurrent_count: 1
    action:
      image: ${input.image as image}
      # invert: true   # uncomment for ControlNet depth that expects farther=brighter
  ```
