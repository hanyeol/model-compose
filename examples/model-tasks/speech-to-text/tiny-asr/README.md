# Speech-to-Text TinyASR Model Task Example

This example demonstrates how to transcribe audio into plain text using **TinyASR**, a compact INT4-quantized speech recognizer released by Telegram in December 2026. Each language pack is 30–40 MB and runs entirely on the CPU, making it practical for small instances, edge devices, and environments without GPUs.

## Overview

This workflow provides local speech-to-text transcription that:

1. **Tiny Footprint**: Each language pack is only 30–40 MB on disk and requires roughly 50 MB of RAM to load
2. **CPU-Only**: No GPU, no CUDA, no torch — runs on any x86-64 or Apple Silicon machine
3. **Language Packs**: One pack per language or language group (e.g. `ko` for Korean, `en-ru-uk` for English/Russian/Ukrainian); packs are fetched on first use and cached locally
4. **Word Timestamps**: Per-word start/end timings are available when `return_timestamps` is enabled
5. **Offline Mode**: A local `.tzf.gz` pack file can be used with `offline: true` to avoid any network access
6. **Fast**: Runs at roughly 40–120× realtime on a modern CPU; suitable for large batch transcription or parallel streams

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Python 3.12 or newer (the `tinyasr` package's minimum)
- Sufficient disk space to cache language packs (30–40 MB each)

### Why TinyASR

Compared to Whisper-class models, TinyASR sits at the "good enough and very small" end of the spectrum:

**Benefits:**
- **Size**: Each language pack is an order of magnitude smaller than Whisper-small
- **Speed**: No GPU required; typically much faster than Whisper-large on the same CPU
- **Privacy**: All audio processing happens locally; no data leaves the machine
- **Low Setup Cost**: No torch, no CUDA toolkit, no Xet — just the `tinyasr` wheel

**Trade-offs:**
- **Accuracy Ceiling**: Falls short of Whisper-large on clean narration benchmarks; quality on telephony and noisy audio is not separately measured upstream — validate on your own samples
- **License**: The `tinyasr` Python wheel is licensed under GPL-3.0-or-later and is not installed by model-compose by default; install it explicitly (`pip install tinyasr`) to opt in
- **No Span Restriction**: `span` (time-range clipping) is not supported; clip audio externally if you need partial decoding
- **No Live Token Stream**: `streaming: true` re-emits decoded segments after the whole clip finishes, rather than producing tokens incrementally

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/speech-to-text/tiny-asr
   ```

2. Install the optional TinyASR dependency (GPL-3.0-or-later):
   ```bash
   pip install tinyasr
   ```

3. No additional environment configuration is required — the language pack is downloaded on first run and cached locally.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/call.wav" \
     -F 'input={"audio": "@audio", "language": "ko"}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an audio file (MP3, WAV, FLAC, M4A, etc.)
   - Optionally set `language` — leave as `ko` for the default Korean pack
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"audio": "/path/to/call.wav", "language": "ko"}' \
     | jq -r '.transcription' > transcript.txt
   ```

## Component Details

### Speech to Text Model Component (Default)
- **Type**: Model component with speech-to-text task
- **Purpose**: Local CPU-only transcription using a single TinyASR language pack
- **Pack**: `ko` (Korean)
- **Family**: tiny-asr
- **Features**:
  - Automatic pack download and caching on first use
  - INT4 weights with multi-threaded decoding
  - Optional offline mode with a local `.tzf.gz` file

### Model Information: TinyASR
- **Developer**: Telegram Messenger (engine by dkaraush; released December 2026)
- **Architecture**: Custom small ASR engine, INT4-quantized
- **Available Packs**: 75+ languages across ~35 packs (e.g. `ko`, `ja`, `zh`, `en-ru-uk`, `fr-de`, `es-it-pt`)
- **Capabilities**: Multilingual transcription with optional word-level timestamps and automatic language detection within a pack

## Workflow Details

### "Speech to Text (TinyASR)" Workflow (Default)

**Description**: Transcribe audio into text with a CPU-only TinyASR language pack.

#### Job Flow

This example uses a simplified single-component configuration without explicit jobs.

```mermaid
graph TD
    J1((Default<br/>job))
    C1[TinyASR<br/>component]

    J1 -.-> C1
    C1 -.-> |transcript| J1

    Input((Input)) --> J1
    J1 --> Output((Output))
```

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `audio` | audio | Yes | - | Input audio file (MP3, WAV, FLAC, M4A, etc.) |
| `language` | text | No | `ko` | Language code recognized by the loaded pack; omit to let the pack auto-detect |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `transcription` | text | Full transcript as a single plain-text string |

## System Requirements

### Minimum Requirements
- **RAM**: 1GB (the pack itself uses roughly 50MB)
- **Disk Space**: 50MB per language pack
- **CPU**: Any x86-64 (glibc 2.28+) or Apple Silicon machine; multi-core helps throughput
- **Internet**: Required for the first pack download only

### Performance Notes
- First run downloads the chosen language pack (30–40 MB)
- Model loading typically completes in under a second after the pack is cached
- CPU thread count is tunable via the component's `threads` field

## Customization

### Picking a Different Language Pack

Swap the `pack` field for any code TinyASR publishes. Multi-language packs share weights across related languages:

```yaml
component:
  type: model
  task: speech-to-text
  driver: custom
  family: tiny-asr
  pack: en-ru-uk       # English, Russian, Ukrainian in one pack
```

Common choices: `ko`, `ja`, `zh`, `fr-de`, `es-it-pt`, `ar`, `hi-mr-ur`, `en-ru-uk`, `nl-sv-no-da-is-af`.

### Returning Word-Level Timestamps

Flip `return_timestamps` on and set `timestamp_level: word` to get per-word start/end times:

```yaml
workflow:
  job:
    input: ${input}
    output:
      transcription: ${output as json}

component:
  action:
    audio: ${input.audio as audio}
    language: ${input.language | ko}
    return_timestamps: true
    timestamp_level: word
```

### Offline Operation with a Local Pack

Point `pack` at a `.tzf.gz` file on disk and set `offline: true` to avoid any network access at load time:

```yaml
component:
  type: model
  task: speech-to-text
  driver: custom
  family: tiny-asr
  pack: /opt/tinyasr-packs/ko.tzf.gz
  offline: true
```

### Tuning CPU Threads

Raise the thread count for higher throughput on multi-core machines. A single decoder is not embarrassingly parallel, so returns diminish quickly past 4 threads:

```yaml
component:
  type: model
  task: speech-to-text
  driver: custom
  family: tiny-asr
  pack: ko
  threads: 4
```

## Troubleshooting

### Common Issues

1. **"No module named 'tinyasr'"**: Install the wheel explicitly with `pip install tinyasr` — it is not pulled in by default
2. **Pack Download Fails**: Check internet connectivity; for air-gapped installs, fetch the `.tzf.gz` file yourself and use `offline: true` with a local path
3. **Empty Transcript on Very Short Clips**: TinyASR's internal VAD may drop sub-second inputs; pad the audio or disable VAD upstream
4. **Degraded Accuracy on Telephony Audio**: TinyASR expects 16 kHz mono; ensure upstream conversion from 8 kHz does not introduce artifacts, and consider a denoising pass before transcription

### Performance Optimization

- **Language**: Setting `language` explicitly skips detection within multi-language packs and is marginally faster
- **Threads**: Increase `threads` up to your available core count; diminishing returns set in around 4
- **Batching**: For large corpora, run multiple workflow invocations in parallel instead of increasing threads on a single decoder

## Related Examples

- [speech-to-text](../speech-to-text) — Stock Whisper via HuggingFace transformers
- [speech-to-text-faster-whisper](../speech-to-text-faster-whisper) — Faster long-form transcription with CTranslate2
- [speech-to-text-crisper-whisper](../speech-to-text-crisper-whisper) — Verbatim transcription with word-level timestamps
- [speech-to-text-vibevoice](../speech-to-text-vibevoice) — Long-form transcription with speaker attribution
