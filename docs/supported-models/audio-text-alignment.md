# audio-text-alignment

Forced alignment — given an audio clip and its reference transcript, return per-word (or per-character) timestamps. Runs a CTC acoustic model (`AutoModelForCTC`) and uses a Viterbi-style decode against the transcript to produce frame-accurate time offsets. Useful for subtitle timing, lip-sync preparation, and dataset curation.

### Wav2Vec2 (Korean)

Facebook's XLS-R Wav2Vec2 CTC fine-tuned on Korean by `kresnik`. The only checkpoint currently wired up for forced alignment — pick for Korean audio; for other languages, substitute another Wav2Vec2-CTC checkpoint with the same `architecture: wav2vec2` setting.

- **Checkpoints**: `kresnik/wav2vec2-large-xlsr-korean`
- **Format / Driver**: `safetensors` / `huggingface` (`wav2vec2`)
- **Devices**: CUDA (RTX 4090 class) / Apple Silicon (MPS)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (317M at fp16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: audio-text-alignment
    driver: huggingface
    architecture: wav2vec2
    model: kresnik/wav2vec2-large-xlsr-korean
    device: cuda
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      text: ${input.text}
      chunk_length: ${input.chunk_length | 30s}
      chunk_overlap: ${input.chunk_overlap | 1s}
      return_confidence: true
  ```
