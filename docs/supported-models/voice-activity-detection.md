# `voice-activity-detection` — Supported Models

### Silero VAD

The de-facto lightweight VAD; a tiny torch/ONNX model from `snakers4/silero-vad` that runs real-time on CPU and ships seven ONNX quantization variants for deployment flexibility.

- **Checkpoints**: `snakers4/silero-vad` (torch.hub, `silero_vad` package auto-loaded)
- **Format / Driver**: `onnx` · `pt` / `custom` (`silero`)
- **Devices**: CPU
- **Runtime**: `native`
- **Demands (estimated)**: sub-GB RAM
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: voice-activity-detection
    driver: custom
    family: silero
    device: cpu
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      sample_rate: ${input.sample_rate | 16000}
      params:
        threshold: ${input.threshold | 0.5}
        min_speech_duration: ${input.min_speech_duration | 250ms}
        max_speech_duration: ${input.max_speech_duration | 30s}
        min_silence_duration: ${input.min_silence_duration | 500ms}
        speech_padding_time: ${input.speech_padding_time | 100ms}
  ```
