# `speaker-diarization` — Supported Models

### Nemotron Diarization

NVIDIA's ~100M-param Sortformer-based diarizer that emits per-frame logits for up to 8 concurrent speakers; a solid default when you want a single HF-loaded model and optional low-latency streaming modes.

- **Checkpoints**: `nvidia/Nemotron-3-Diarization`
- **Format / Driver**: `safetensors` / `huggingface` (requires `trust_remote_code: true`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: ~1 GB VRAM
- **License**: Other (NVIDIA)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: speaker-diarization
    driver: huggingface
    model: nvidia/Nemotron-3-Diarization
    trust_remote_code: true
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      params:
        min_segment_duration: ${input.min_segment_duration | 0s}
        merge_gap: ${input.merge_gap | 0s}
  ```

### pyannote

The pyannote 3.1 pipeline is the long-running community default; pick it when you need offline diarization with configurable speaker counts and well-understood behavior.

- **Checkpoints**: `pyannote/speaker-diarization-3.1`
- **Format / Driver**: `safetensors` / `custom` (`pyannote`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: sub-GB to ~1 GB VRAM
- **License**: MIT (gated)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: speaker-diarization
    driver: custom
    family: pyannote
    # Gated — accept license at https://huggingface.co/pyannote/speaker-diarization-3.1 and set HF_TOKEN.
    model: pyannote/speaker-diarization-3.1
    device: cpu
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      speaker_count: ${input.speaker_count}
      min_speaker_count: ${input.min_speaker_count}
      max_speaker_count: ${input.max_speaker_count}
      params:
        min_segment_duration: ${input.min_segment_duration | 0s}
        merge_gap: ${input.merge_gap | 0s}
  ```
