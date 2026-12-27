# `shot-boundary-detection`

Detect hard cuts and gradual transitions in a video and emit per-frame shot-change probabilities (plus thresholded shot ranges). This is the lightweight preprocessor behind any downstream video task that needs per-shot context — captioning, highlight picking, scene-level retrieval.

### TransNetV2

soCzech's compact CNN for fast shot transition detection — runs a 100-frame sliding window of 27x48 RGB thumbnails and emits one shot-change probability per frame. Tiny (<500 MB), fast on CPU, and stronger on gradual transitions than classic histogram cuts.

- **Checkpoints**: `ToughStone/transnetv2-weights`
- **Format / Driver**: `pt` / `custom` (`transnetv2`)
- **Devices**: CPU / CUDA (RTX 4090)
- **Runtime**: `native`
- **Demands (estimated)**: `cpu`/`cuda: <0.5GB`.
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: shot-boundary-detection
    driver: custom
    family: transnetv2
    model: ToughStone/transnetv2-weights
    device: cuda
    max_concurrent_count: 1
    action:
      video: ${input.video as video}
  ```
