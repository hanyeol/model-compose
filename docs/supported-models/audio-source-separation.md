# `audio-source-separation` — Supported Models

### SAM-Audio

Meta's segment-anything-style universal audio source separator; prompted by a natural-language description, it isolates any sound from a mixture (non-music general audio) and is the only family wired into this task.

- **Checkpoints**: `facebook/sam-audio-small` (the `-large` variant does not fit a single 24 GB GPU)
- **Format / Driver**: `safetensors` / `custom` (`sam-audio`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `virtualenv`
- **Demands (estimated)**: fits on a single 24 GB GPU with `precision: float16`
- **License**: MIT (gated — request access on HF)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: audio-source-separation
    driver: custom
    family: sam-audio
    # Gated — request access at https://huggingface.co/facebook/sam-audio-small and set HF_TOKEN.
    model: facebook/sam-audio-small
    device: cuda
    precision: float16
    preload: true
    max_concurrent_count: 1
    runtime:
      type: virtualenv
      driver: python
      path: .venv/sam-audio
      env:
        PYTORCH_CUDA_ALLOC_CONF: expandable_segments:True
    action:
      audio: ${input.audio as audio}
      prompt: ${input.prompt}
      params:
        predict_spans: ${input.predict_spans | false}
        reranking_candidates: ${input.reranking_candidates | 1}
  ```
