# MDX-Net Music Source Separation Example

This example demonstrates vocal / instrumental separation using the MDX-Net family — the lightweight ONNX-based voice-isolation models from the Ultimate Vocal Remover (UVR) project.

## Overview

MDX-Net runs through ONNX Runtime instead of PyTorch, which makes it the lightest member of model-compose's music-source-separation family:

1. **ONNX Runtime inference** — no PyTorch at runtime; dtype is baked into the ONNX graph
2. **CPU-friendly** — small checkpoints (~60 MB), no heavy transformer stacks
3. **Two stems** — `vocals` and `instrumental`; instrumental is derived as `mix - vocals`
4. **44.1 kHz stereo** — fixed by the UVR training recipe

Positioning against the siblings in this folder:

- `demucs` / `mdx23c` — heavier PyTorch models; produce more stems (vocals/drums/bass/other) and generally cleaner results for full-band music
- `mdx-net` (this example) — fastest, smallest, vocal-focused

For four-stem separation or higher fidelity, chain with `demucs`. For drum-piece splitting of the drums stem, see `mdx23c-drumsep`.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Python environment with `onnxruntime`, `numpy`, `soxr` (declared as component setup requirements and auto-installed on first run)
- The checkpoint is ~60 MB and downloaded on first use via HuggingFace Hub

### Checkpoint

The YAML points at a common vocal-isolation model from the Politrees UVR_resources mirror:

- `UVR-MDX-NET-Inst_HQ_3.onnx` — HQ version 3 of the instrumental-trained MDX-Net (good general-purpose vocal remover)

Any MDX-Net ONNX that follows the UVR standard shape (STFT input of 3072 frequency bins, 256 time frames, 44.1 kHz) works — swap `filename` to switch checkpoints. Popular alternatives include `UVR_MDXNET_Main.onnx`, `UVR-MDX-NET-Inst_Main.onnx`, and `UVR_MDXNET_KARA_2.onnx`.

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
     -F "input={\"audio\": \"@audio\"}" \
     -o separated.json
   ```

   **Using Web UI:** open http://localhost:8081, upload an audio file, click "Run Workflow".

   **Using CLI:**
   ```bash
   model-compose run --input '{"audio": "/path/to/your/song.mp3"}'
   ```

## Component Details

- **Driver**: `custom`, family `mdx-net`
- **Backend**: ONNX Runtime (CUDAExecutionProvider / CPUExecutionProvider selected automatically from the component's `device:` field)
- **Processing**: Chunked STFT with 50% overlap, Hann-window overlap-add
- **Output**: WAV streams at 44.1 kHz stereo, 16-bit PCM

## Customization

### Pick a Single Stem

Request only the vocals to avoid returning the derived instrumental stem:

```yaml
action:
  audio: ${input.audio as audio}
  params:
    stems: [ vocals ]
```

### CPU vs GPU

Since the backend is ONNX Runtime, the `device:` field on the component maps to an ONNX execution provider:

```yaml
component:
  device: cuda   # or: cpu, mps (CoreML provider on Apple Silicon)
```

## Chaining with a Full-Mix Separator

MDX-Net only knows vocal vs instrumental. For four-stem output (vocals / drums / bass / other), run Demucs instead — or chain MDX-Net first to produce a cleaner vocal, then Demucs on the instrumental for the remaining stems.

## Troubleshooting

1. **First run is slow**: The checkpoint is downloaded on first use from HuggingFace Hub; subsequent runs load from the cache
2. **Vocals bleed into instrumental**: Try a different MDX-Net checkpoint — `UVR-MDX-NET-Voc_FT.onnx` is tuned for cleaner voice extraction while `UVR-MDX-NET-Inst_*` is tuned for cleaner instrumental
3. **Output has clicks at chunk boundaries**: Unlikely with the built-in 50% overlap, but if present, try a different checkpoint
4. **CUDA provider not used**: Install `onnxruntime-gpu` instead of `onnxruntime`; the setup requirements auto-pick the right distribution based on the detected hardware
