# `text-to-speech` — Supported Models

### Kokoro

82M-parameter on-device TTS from `hexgrad`; the default pick when latency and footprint matter more than voice cloning — it runs fluidly on CPU and ships a curated English voice catalog.

- **Checkpoints**: `hexgrad/Kokoro-82M`
- **Format / Driver**: `safetensors` / `custom` (`kokoro`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: ~0.5 GB VRAM on CUDA; comfortably real-time on CPU
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-speech
    driver: custom
    family: kokoro
    model: hexgrad/Kokoro-82M
    device: cpu
    max_concurrent_count: 1
    action:
      method: generate
      text: ${input.text as text}
      voice: ${input.voice | af_heart}
      speed: ${input.speed as number | 1.0}
  ```

### Chatterbox

Resemble AI's zero-shot voice cloning model; a popular choice for cloning a speaker from a short 5+ second reference clip with controllable exaggeration and CFG.

- **Checkpoints**: `ResembleAI/chatterbox` (auto-downloaded by `ChatterboxTTS.from_pretrained`)
- **Format / Driver**: `safetensors` / `custom` (`chatterbox`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: ~2-4 GB VRAM on CUDA
- **License**: MIT
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-speech
    driver: custom
    family: chatterbox
    model: ResembleAI/chatterbox
    device: auto
    max_concurrent_count: 1
    action:
      method: clone
      text: ${input.text as text}
      reference_audio: ${input.reference_audio as audio}
  ```

### Qwen3-TTS

Alibaba's 1.7B Qwen3-based TTS family with three task-specific checkpoints: `Base` for plain generation, `VoiceDesign` for description-driven voice creation, and `CustomVoice` for zero-shot cloning.

- **Checkpoints**: `Qwen/Qwen3-TTS-12Hz-1.7B-Base`, `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign`, `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice`
- **Format / Driver**: `safetensors` / `custom` (`qwen`)
- **Devices**: CUDA (RTX 4090 class), CPU viable for Base
- **Runtime**: `native`
- **Demands (estimated)**: ~4 GB VRAM at bfloat16 (1.7B params)
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-speech
    driver: custom
    family: qwen
    model: Qwen/Qwen3-TTS-12Hz-1.7B-Base
    device: cuda:0
    max_concurrent_count: 1
    action:
      method: clone
      text: ${input.text as text}
      reference_audio: ${input.reference_audio as audio}
      reference_text: ${input.reference_text as text}
  ```

### CosyVoice

FunAudioLLM's streaming zero-shot TTS at 24 kHz; CosyVoice2-0.5B is the compact default and supports cross-lingual cloning without a reference transcript.

- **Checkpoints**: `FunAudioLLM/CosyVoice2-0.5B`
- **Format / Driver**: `safetensors` / `custom` (`cosyvoice`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: ~2 GB VRAM at bfloat16 (0.5B params)
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-speech
    driver: custom
    family: cosyvoice
    model: FunAudioLLM/CosyVoice2-0.5B
    device: auto
    max_concurrent_count: 1
    action:
      method: clone
      text: ${input.text as text}
      reference_audio: ${input.reference_audio as audio}
      reference_text: ${input.reference_text as text | ""}
  ```

### FireRedTTS3

FireRedTeam's multilingual TTS covering 24 languages and 21 Chinese dialects at 24 kHz; the `base` preset handles zero-shot cloning while `instruct` adds voice design and semantic/acoustic editing.

- **Checkpoints**: `FireRedTeam/FireRedTTS3`
- **Format / Driver**: `safetensors` / `custom` (`fireredtts3`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: ~4-6 GB VRAM
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-speech
    driver: custom
    family: fireredtts3
    preset: base
    model: FireRedTeam/FireRedTTS3
    device: auto
    max_concurrent_count: 1
    action:
      method: clone
      text: ${input.text as text}
      reference_audio: ${input.reference_audio as audio}
      reference_text: ${input.reference_text as text | ""}
  ```

### Supertonic

Supertone's ONNX-native multilingual TTS running at 44.1 kHz; ideal for CPU-only deployments where INT8 ONNX and built-in M1-M5 / F1-F5 voices are enough.

- **Checkpoints**: `supertone-oss-archive/supertonic-3` (rev `aafc6e32416a594460b32413efc49d7fe4ce6d46`)
- **Format / Driver**: `safetensors` / `custom` (`supertonic`)
- **Devices**: CPU (ONNX Runtime)
- **Runtime**: `native`
- **Demands (estimated)**: sub-GB RAM on CPU
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-speech
    driver: custom
    family: supertonic
    model:
      repository: supertone-oss-archive/supertonic-3
      revision: aafc6e32416a594460b32413efc49d7fe4ce6d46
    device: cpu
    max_concurrent_count: 1
    action:
      method: generate
      text: ${input.text as text}
      voice: ${input.voice as select/M1,M2,M3,M4,M5,F1,F2,F3,F4,F5 | F1}
      language: ${input.language | en}
      speed: ${input.speed as number | 1.05}
  ```

### LuxTTS

YatharthS's ZipVoice-based zero-shot cloning TTS at 48 kHz; pick it when you want higher sample-rate output than CosyVoice/FireRedTTS and the cloning-only surface is enough.

- **Checkpoints**: `YatharthS/LuxTTS`
- **Format / Driver**: `safetensors` / `custom` (`luxtts`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: ~2-4 GB VRAM
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-speech
    driver: custom
    family: luxtts
    model: YatharthS/LuxTTS
    device: auto
    max_concurrent_count: 1
    action:
      method: clone
      text: ${input.text as text}
      reference_audio: ${input.reference_audio as audio}
  ```

### TaDa

Hume AI's Text-Acoustic Dual Alignment cloning model; the 1B variant targets English, and `HumeAI/tada-3b-ml` adds multilingual coverage.

- **Checkpoints**: `HumeAI/tada-1b` + `HumeAI/tada-codec`
- **Format / Driver**: `safetensors` / `custom` (`tada`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: ~4-6 GB VRAM for the 1B variant
- **License**: Apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-speech
    driver: custom
    family: tada
    model: HumeAI/tada-1b
    device: auto
    max_concurrent_count: 1
    action:
      method: clone
      text: ${input.text as text}
      reference_audio: ${input.reference_audio as audio}
      reference_text: ${input.reference_text as text}
  ```
