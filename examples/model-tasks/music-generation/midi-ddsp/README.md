# MIDI-DDSP Synthesis Example

This example renders a monophonic MIDI file into expressive instrumental audio with Google Magenta's MIDI-DDSP, running through model-compose's `music-generation` task (family `midi-ddsp`). MIDI-DDSP is a two-stage model: an expression generator produces per-note performance controls (vibrato, brightness, attack noise, volume, ...), then a DDSP synthesizer renders a waveform for the chosen orchestral instrument.

## Overview

- **Family**: `midi-ddsp` (custom driver)
- **Upstream**: [magenta/midi-ddsp](https://github.com/magenta/midi-ddsp)
- **Instruments**: 13 URMP-trained voices — violin, viola, cello, double-bass, flute, oboe, clarinet, saxophone, bassoon, trumpet, horn, trombone, tuba
- **Output**: 16 kHz mono WAV
- **Input constraint**: **Monophonic** MIDI only; polyphonic parts raise an error
- **License**: Apache-2.0

## Model Setup (manual)

Unlike most examples in this repo, MIDI-DDSP cannot auto-download weights — the upstream checkpoints live inside the `midi-ddsp` Python package rather than on the HuggingFace Hub. You need to materialize them locally first:

```bash
pip install midi-ddsp
midi_ddsp_download_model_weights
```

The downloader prints the resulting directory. Copy or symlink it to `./models` next to `model-compose.yml` so the layout looks like:

```
models/
├── synthesis_generator/
│   ├── 50000.index
│   └── 50000.data-00000-of-00001
├── expression_generator/
│   ├── 5000.index
│   └── 5000.data-00000-of-00001
└── train.log
```

## Preparation

- model-compose installed and on your PATH
- Python environment compatible with `tensorflow>=2.7,<=2.11` (TF 2.11 is the upstream cap — newer TF versions are not supported)
- `midi-ddsp`, `pretty_midi`, and `protobuf<=3.20` are pulled automatically on first run
- ~500 MB disk for the checkpoint directory; CPU is sufficient for short clips

## How to Run

Start the controller:

```bash
model-compose up
```

Render a MIDI file with the default violin voice:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "midi=@/path/to/melody.mid" \
  -F 'input={"midi": "@midi", "instrument": "violin"}' \
  --output rendered.wav
```

Or open the Gradio UI at http://localhost:8081, upload a MIDI file, pick an instrument, and download the audio.

## Workflow

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `midi` | file (.mid) | yes | - | Monophonic MIDI input |
| `instrument` | text | no | `violin` | One of the 13 URMP voices |
| `pitch_offset` | number | no | `0` | Semitone transposition applied before synthesis |
| `speed_rate` | number | no | `1.0` | Playback-rate multiplier applied to note timings |

Output: audio/wav (16 kHz mono).

## Tips

- MIDI-DDSP cannot synthesize chords. If your MIDI contains overlapping notes inside a single track, pre-split it into one monophonic line per part before calling the workflow.
- Instrument names use hyphens in the API (`double-bass`), which the driver translates to the two-word form the model expects.
- Expression controls (vibrato extent, brightness, attack noise, volume, volume fluctuation) can be fixed per-request in `params:` — uncomment them in `model-compose.yml` to override the expression generator's per-note values with a global constant.
- TensorFlow pin is tight (<=2.11) because upstream training APIs break on newer TF; let the driver manage its own environment rather than mixing with other TF projects.
