# music-pitch-estimation

Estimate the fundamental-frequency (f0) contour of a monophonic recording — vocals, violin, saxophone, etc. Returns a per-frame pitch track (Hz or MIDI) and optional per-frame activation vectors.

### PESTO

Self-supervised pitch estimator from Alain Riou et al. (ISMIR 2023) trained on CQT inputs with an equivariant objective — strong accuracy without labelled data. Pick this when you want a current-SOTA open pitch tracker that runs on CPU for short clips and on CUDA for long files; the `onnx` backend offers a lighter runtime via a sidecar onnxruntime session.

- **Checkpoints**: `aRI0U/PESTO-pitch-estimation` bundle (`mir-1k_g7` default); any `.ckpt` from the PESTO release
- **Format / Driver**: `pt` / `custom` (`pesto`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: <1GB` / `cpu: <1GB`
- **License**: cc-by-4.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: music-pitch-estimation
    driver: custom
    family: pesto
    backend: torch
    device: auto
    # model: mir-1k_g7         # default; or a local .ckpt path
    # step_size: 10.0          # CQT hop in ms
    # precision: float16       # fp16 on CUDA
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      pitch_unit: ${input.pitch_unit | hz}
      return_metadata: ${input.return_metadata as boolean | true}
      return_activations: false
      params:
        reduction: alwa        # alwa | argmax | weighted
        num_chunks: 1
  ```
