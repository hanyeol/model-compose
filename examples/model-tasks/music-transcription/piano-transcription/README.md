# Piano Transcription Example

This example transcribes a piano recording into per-note events and a MIDI file using ByteDance's "High-resolution Piano Transcription" model (ICASSP 2021), through model-compose's `music-transcription` task (family `piano-transcription`). The model is tuned specifically for solo piano audio and includes both note onset/offset detection and sustain-pedal recognition.

## Overview

- **Family**: `piano-transcription` (custom driver)
- **Model**: ByteDance high-resolution piano transcription (`note_F1=0.9677_pedal_F1=0.9186.pth`)
- **Upstream**: [`piano_transcription_inference`](https://github.com/bytedance/piano_transcription) on PyPI
- **Input**: Piano audio (any format ffmpeg accepts); resampled to 16 kHz mono internally
- **Output**: MIDI file + per-note events + duration metadata
- **License**: Apache-2.0

## Model Setup (automatic)

The `piano_transcription_inference` package normally downloads the checkpoint by shelling out to `wget`, which fails on platforms where `wget` is absent (macOS by default) or when Zenodo rejects the default User-Agent. The driver sidesteps that: on first run it fetches `note_F1=0.9677_pedal_F1=0.9186.pth` directly from Zenodo with a programmatic User-Agent and caches it under model-compose's model cache. No manual download needed.

## Preparation

- model-compose installed and on your PATH
- GPU strongly recommended (CUDA or Apple Silicon MPS); CPU works but is 10-30x slower on a full track
- 4 GB+ RAM / VRAM headroom
- `piano_transcription_inference`, `torch`, `audioread`, `numpy`, and `soxr` are pulled automatically on first run

## How to Run

Start the controller:

```bash
model-compose up
```

Transcribe a piano recording:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/piano.wav" \
  -F 'input={"audio": "@audio"}' \
  --output transcription-response.json
```

Or open the Gradio UI at http://localhost:8081, upload audio, and inspect the returned MIDI / notes / duration.

## Workflow

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `audio` | audio (file) | yes | - | Piano recording to transcribe |
| `return_midi` | boolean | no | `true` | Include the rendered MIDI file in the response |
| `return_notes` | boolean | no | `true` | Include per-note events (onset, offset, pitch, velocity) |
| `return_metadata` | boolean | no | `true` | Include processing metadata (duration) |

Output fields:

| Field | Type | Description |
|-------|------|-------------|
| `midi` | file (audio/midi) | Transcribed MIDI; includes sustain-pedal events |
| `notes` | json | List of `{start_time, end_time, pitch, velocity}` entries (velocity normalized to 0.0-1.0) |
| `duration` | number | Input audio duration in seconds |

## Tips

- This model is **solo-piano specific**. On other instruments or mixes with vocals / drums the F1 collapses — use `game` or `basic-pitch` siblings for general-purpose polyphonic transcription.
- Thresholds (`onset_threshold`, `offset_threshold`, `frame_threshold`, `pedal_offset_threshold`) default to the paper's published values. Lower `onset_threshold` to capture more soft notes; raise it to suppress false positives from pedal resonance.
- The returned MIDI already encodes sustain-pedal events, so re-rendering the MIDI through a soft-synth preserves the original pedaling.
- Velocity in the `notes` output is scaled to 0.0-1.0 (divide-by-128 of the raw MIDI value); multiply by 127 when writing your own MIDI from this list.
