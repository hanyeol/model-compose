# `active-speaker-detection` — Supported Models

### Light-ASD

Light audio-visual active-speaker detector from `Junhua-Liao/Light-ASD`; expects per-frame face boxes from a tracker (e.g. InsightFace) and pairs face crops with 16 kHz MFCC features to score who is speaking.

- **Checkpoints**: `Junhua-Liao/Light-ASD` upstream (presets: `finetuning-talkset` default, `pretrain-ava-cvpr`)
- **Format / Driver**: `pt` / `custom` (`light-asd`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: sub-GB (~1M params)
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: active-speaker-detection
    driver: custom
    family: light-asd
    preset: finetuning-talkset
    max_concurrent_count: 1
    action:
      frames: ${input.frames}
      frame_rate: ${input.frame_rate}
      audio: ${input.audio}
      tracks: ${input.tracks}
      return_speakers: true
      return_timeline: true
      return_metadata: true
      params:
        smoothing_window: 0.4s
        threshold: 0.0
        min_segment_duration: 0.3s
        merge_gap: 0.2s
  ```
