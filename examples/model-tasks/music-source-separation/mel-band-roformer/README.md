# Mel-Band RoFormer Music Source Separation Example

This example demonstrates vocal extraction with the Mel-Band RoFormer family in model-compose — a transformer-based separator that operates on mel-scaled frequency bands.

## Overview

Mel-Band RoFormer (Lu et al., 2024) is the mel-scaled variant of the RoFormer architecture. It splits the STFT into mel-scaled frequency bands and passes each through alternating time + frequency transformer blocks. Compared to the broadband BS-RoFormer sibling:

1. **Perceptually-weighted spectrum** — mel bands match human hearing more closely
2. **Cleaner vocals** — the current state-of-the-art for single-vocal extraction on MUSDB18-HQ
3. **Slightly heavier** — per-chunk compute is higher than BS-RoFormer; makes up for it with fewer artifacts

Positioning against the other separators in this folder:

- `demucs` — four stems (vocals/drums/bass/other), hybrid time + spectrogram network, mature baseline
- `mdx23c` / `mdx23c-drumsep` — TFC-TDF v3; strong at multi-stem splits and drum-piece separation
- `mdx-net` — ONNX-only, light and fast; two stems
- `mel-band-roformer` (this example) — highest-quality single-vocal extraction

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Python environment with `torch`, `torchaudio`, `bs-roformer`, `einops`, `rotary-embedding-torch`, `librosa`, `numpy`, `soxr`, `safetensors` (declared as component setup requirements and auto-installed on first run)
- The checkpoint is ~700 MB and downloaded on first use via HuggingFace Hub
- CUDA GPU strongly recommended; CPU works but is 10-20x slower

### Checkpoint

The YAML points at KimberleyJensen's community Mel-Band RoFormer vocal checkpoint:

- Repo: `KimberleyJensen/Mel-Band-Roformer-Vocal-Model`
- File: `MelBandRoformer.ckpt`
- Reported quality: SDR ≈ 10.5 on MUSDB18-HQ vocals

Any Mel-Band RoFormer `.ckpt` or `.safetensors` works, as long as the YAML `params:` block exactly matches the checkpoint's training configuration — upstream repos usually publish a training YAML alongside the checkpoint that lists the same numbers.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/your/song.mp3" \
     -o vocals.wav
   ```

   **Using Web UI:** open http://localhost:8081, upload an audio file, click "Run Workflow".

   **Using CLI:**
   ```bash
   model-compose run --input '{"audio": "/path/to/your/song.mp3"}'
   ```

## Component Details

- **Driver**: `custom`, family `mel-band-roformer`
- **Model class**: `MelBandRoformer` from the `bs-roformer` package
- **Processing**: Sliding-window inference with configurable chunk duration and overlap, Hann-window cross-fade at the seams
- **Output**: WAV stream at 44.1 kHz stereo, 16-bit PCM (sample rate follows the mel filter bank's training rate)

## Architecture Parameters

The `params:` block under the component tells the loader how to construct the `MelBandRoformer(...)` module. The values must exactly match the checkpoint; a mismatch fails at startup with a `state_dict` shape error.

Common fields to adjust per checkpoint:

| Field                    | Typical values | Notes                                                              |
|--------------------------|----------------|--------------------------------------------------------------------|
| `dim`                    | 192, 256, 384  | Transformer width                                                  |
| `depth`                  | 6, 8, 12       | Number of stacked time+freq blocks                                 |
| `num_stems`              | 1              | 1 for a vocal checkpoint                                           |
| `num_bands`              | 60             | Number of mel bands                                                |
| `sample_rate`            | 44100          | Must match the audio fed to the model                              |
| `stft_n_fft`             | 2048           | STFT window size                                                   |
| `stft_hop_length`        | 441, 512       | 441 when training targets 100 frames/sec at 44.1 kHz               |
| `flash_attn`             | false / true   | Set true only if `flash-attn` is installed                         |

## Customization

### Faster Chunks

Larger chunks reduce stitching overhead but raise peak memory:

```yaml
action:
  audio: ${input.audio as audio}
  params:
    chunk_duration: 12.0   # seconds per inference window
    overlap: 0.5           # fraction of overlap between adjacent chunks
```

### Multi-Stem Checkpoints

If the checkpoint produces more than one stem, expose them individually:

```yaml
component:
  stems: [ vocals, drums, bass, other ]
  params:
    num_stems: 4
    # ... remaining arch params ...
action:
  audio: ${input.audio as audio}
  params:
    stems: [ vocals, drums ]   # request a subset
```

## Troubleshooting

1. **First run is very slow / appears to hang**: The checkpoint is ~700 MB and downloaded on first use. Subsequent runs load from the HuggingFace cache.
2. **`state_dict` shape mismatch at startup**: The `params:` block does not match the checkpoint. Check the training YAML the checkpoint was published with and copy its architecture fields verbatim.
3. **`flash_attn` ImportError**: Either install `flash-attn` or set `flash_attn: false` on the component.
4. **Out of memory on GPU**: Lower `chunk_duration` and `overlap`, or set `component.device: cpu` for a slow fallback
