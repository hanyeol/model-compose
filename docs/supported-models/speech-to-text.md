# `speech-to-text` — Supported Models

### Whisper

OpenAI's multilingual encoder-decoder ASR; `large-v3-turbo` is the default general-purpose choice for 99+ languages with strong accuracy and manageable VRAM.

- **Checkpoints**: `openai/whisper-large-v3-turbo`
- **Format / Driver**: `safetensors` / `huggingface` (`whisper`)
- **Devices**: CPU / CUDA (RTX 4090 class) / MPS
- **Runtime**: `native`
- **Demands (estimated)**: ~1 GB VRAM on CUDA for `large-v3-turbo` (809M params)
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: speech-to-text
    driver: huggingface
    architecture: whisper
    model: openai/whisper-large-v3-turbo
    device: cuda
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      language: ${input.language}
      task: ${input.task as select/transcribe,translate | transcribe}
      return_timestamps: true
  ```

### faster-whisper

CTranslate2 reimplementation of Whisper — 2-4x faster than the HF version and the preferred choice when the target is CPU or long-form batched transcription.

- **Checkpoints**: `deepdml/faster-whisper-large-v3-turbo-ct2`, `Systran/faster-whisper-large-v3`
- **Format / Driver**: `ct2` / `custom` (`faster-whisper`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: ~1 GB VRAM on CUDA (large-v3-turbo CT2); comfortably runs on CPU with int8
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: speech-to-text
    driver: custom
    family: faster-whisper
    model: deepdml/faster-whisper-large-v3-turbo-ct2
    device: cpu
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      language: ${input.language}
      task: ${input.task as select/transcribe,translate | transcribe}
      chunk_length: 30
      return_timestamps: false
  ```

### VibeVoice

Microsoft's long-form ASR with per-speaker attribution; pick the non-streaming checkpoint for up to 60-minute single-pass transcripts, or the streaming variants for incremental chunk output.

- **Checkpoints**: `microsoft/VibeVoice-ASR`, `microsoft/VibeVoice-ASR-Streaming-1.5B`, `microsoft/VibeVoice-ASR-Streaming-7B`
- **Format / Driver**: `safetensors` / `custom` (`vibevoice`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `virtualenv` (both `speech-to-text/vibevoice` and `speech-to-text/vibevoice-streaming` examples pin an isolated venv)
- **Demands (estimated)**: ~15 GB VRAM for 7B at bfloat16; streaming 1.5B fits in ~4 GB
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: speech-to-text
    driver: custom
    family: vibevoice
    model: microsoft/VibeVoice-ASR
    attn_implementation: sdpa
    max_concurrent_count: 1
    runtime:
      type: virtualenv
      driver: python
      path: .venv/vibevoice
    action:
      audio: ${input.audio as audio}
      context_info: ${input.context_info}
      return_timestamps: true
      temperature: 0.0
      streaming: false
  ```

### Voxtral

Mistral AI's 24B audio-language model built on the Mistral LLM decoder; worth the VRAM cost when you need strong multilingual accuracy, translation, or audio reasoning in one pass.

- **Checkpoints**: `mistralai/Voxtral-Small-24B-2507`
- **Format / Driver**: `safetensors` / `huggingface` (`voxtral`)
- **Devices**: CUDA (RTX 4090 class and up)
- **Runtime**: `native`
- **Demands (estimated)**: ~48 GB VRAM at bfloat16; quantized FP8/BnB variants bring this down (see quantization matrix)
- **License**: Apache-2.0 (gated)
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: speech-to-text
    driver: huggingface
    architecture: voxtral
    # Gated — accept license at https://huggingface.co/mistralai/Voxtral-Small-24B-2507 and set HF_TOKEN.
    model: mistralai/Voxtral-Small-24B-2507
    device: cuda
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      language: ${input.language}
      task: ${input.task as select/transcribe,translate | transcribe}
      return_timestamps: true
  ```

### Crisper-Whisper

Verbatim Whisper fork from Nyra Labs with precise word-level timestamps; pick it when disfluencies, repetitions, and exact timing matter more than readable punctuation.

- **Checkpoints**: `nyralabs/CrisperWhisper2.0_large`
- **Format / Driver**: `safetensors` / `custom` (`crisper-whisper`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: ~3 GB VRAM on CUDA (1.5B params); CT2 int8 path available for CPU
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: speech-to-text
    driver: custom
    family: crisper-whisper
    backend: auto
    compute_type: auto
    device: cpu
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      language: ${input.language | en}
      mode: ${input.mode as select/verbatim,intended | verbatim}
      return_timestamps: true
      timestamp_level: word
  ```

### Fun-ASR

FunAudioLLM's multilingual, multi-task ASR with built-in VAD and punctuation; the default `Fun-ASR-MLT-Nano-2512` covers 30+ languages and runs cleanly on CPU.

- **Checkpoints**: `FunAudioLLM/Fun-ASR-MLT-Nano-2512` (driver default)
- **Format / Driver**: `safetensors` / `custom` (`fun-asr`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: sub-GB to ~2 GB VRAM for the Nano tier
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: speech-to-text
    driver: custom
    family: fun-asr
    device: auto
    inverse_text_normalization: true
    voice_activity_detection: true
    punctuation: true
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      language: ${input.language}
      return_timestamps: ${input.return_timestamps as boolean | false}
  ```

### TinyASR

Telegram's INT4-quantized Zipformer ASR — the lightest CPU option at 30–38 MiB per language pack across 74+ languages; ships built-in VAD, language ID, punctuation, and word-level timestamps.

- **Checkpoints**: `TelegramMessenger/TinyASR` (driver default); `pack` selects the language pack (e.g. `ko`, `en-ru-uk`, or a path to a local `.tzf.gz`)
- **Format / Driver**: `tzf` (INT4) / `custom` (`tiny-asr`)
- **Devices**: CPU only (GPU hints are ignored)
- **Runtime**: `native`
- **Demands (estimated)**: ~100 MiB RAM per pack; no VRAM
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: speech-to-text
    driver: custom
    family: tiny-asr
    pack: ko
    threads: 2
    max_concurrent_count: 1
    action:
      audio: ${input.audio as audio}
      language: ${input.language}
      return_timestamps: false
  ```
