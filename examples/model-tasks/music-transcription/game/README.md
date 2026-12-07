# GAME Vocal Transcription Example

This example transcribes sung vocals into per-note events and a MIDI file with the [openvpi GAME](https://github.com/openvpi/GAME) model, through model-compose's `music-transcription` task (family `game`). GAME is a general-purpose, language-aware monophonic vocal transcriber — it was designed for singing voice and performs well across English, Japanese, Chinese, and more.

## Overview

- **Family**: `game` (custom driver, ONNX Runtime backend)
- **Upstream**: openvpi/GAME v1.0.3 release bundles
- **Bundles**: `small`, `medium` (default), `large`
- **Input**: Vocal recording (any format ffmpeg accepts); resampled to the model's native sample rate internally
- **Output**: MIDI file + per-note events + duration metadata
- **License**: MIT

## Model Setup (automatic)

Set `model:` to `small`, `medium`, or `large`. On first run the driver downloads the matching `GAME-1.0.3-<size>-onnx.zip` from the openvpi GitHub releases, extracts the five ONNX modules + `config.json`, and caches them under model-compose's model cache. No manual download is required.

## Preparation

- model-compose installed and on your PATH
- `onnxruntime` (with GPU/CUDA/CoreML extras when available) is pulled automatically on first run
- `numpy`, `soxr`, `pretty_midi` also installed on first run
- GPU is helpful on long recordings but CPU works fine on short clips

## How to Run

Start the controller:

```bash
model-compose up
```

Transcribe a sung vocal clip:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/vocal.wav" \
  -F 'input={"audio": "@audio", "language": "en"}' \
  --output response.json
```

Or open the Gradio UI at http://localhost:8081, upload audio, and inspect the returned MIDI / notes / duration.

## Workflow

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `audio` | audio (file) | yes | - | Vocal recording to transcribe |
| `language` | text | no | - | Target language code (e.g. `en`, `ja`, `zh`). Omit for the model's universal setting |
| `return_midi` | boolean | no | `true` | Include the rendered MIDI file in the response |
| `return_notes` | boolean | no | `true` | Include per-note events |
| `return_metadata` | boolean | no | `true` | Include duration metadata |

Output fields:

| Field | Type | Description |
|-------|------|-------------|
| `midi` | file (audio/midi) | Transcribed MIDI (tempo fixed at 120 BPM so seconds round-trip through ticks) |
| `notes` | json | List of `{start_time, end_time, pitch, velocity}` entries |
| `duration` | number | Input audio duration in seconds |

## Tips

- GAME is **monophonic** — feed it an isolated vocal track. For songs with backing music, run a source-separation step first (see the `music-source-separation` examples) and transcribe the extracted vocal stem.
- GAME does not predict velocity; the driver emits a constant placeholder so downstream MIDI writers still see non-zero note velocities.
- The bundle size trades speed against transcription quality: `small` is the fastest, `large` the most accurate. Start with `medium`.
- The `language` list for a given bundle lives in its `config.json` — passing an unsupported language raises a clear error listing the available codes.
- `d3pm_steps` only affects bundles exported with `loop=true`; for other bundles the value is ignored.
