# `voice-embedding` — Supported Models

### pyannote

The pyannote embedding network is a 17M-parameter speaker embedding extractor; the default pick when you need x-vector style speaker vectors for downstream clustering or verification.

- **Checkpoints**: `pyannote/embedding`
- **Format / Driver**: `safetensors` / `custom` (`pyannote`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: sub-GB (17M params, ~17.6 MB ONNX)
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: voice-embedding
    driver: custom
    family: pyannote
    model: pyannote/embedding
    device: cpu
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      params:
        normalize: ${input.normalize | true}
        sample_rate: ${input.sample_rate | 16000}
  ```
