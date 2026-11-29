# Audio Source Separation Model Task Example (SAM-Audio)

This example demonstrates how to isolate an arbitrary sound from a complex audio mixture using model-compose's `audio-source-separation` task with Meta's **SAM-Audio** model, guided by a natural-language description of the target sound.

## Overview

The workflow returns a WAV file containing only the sound described by your prompt — anything else is discarded:

1. **Language-queried separation**: Describe the target sound in plain text (for example, `thunder`, `man speaking`, `car honking`)
2. **Isolation via a foundation model**: SAM-Audio-Small is pulled from HuggingFace on first run (the small variant fits on a single 24 GB GPU in `float16`)
3. **Optional time anchoring**: Narrow the target to specific `{start, end}` spans when the sound only occurs in part of the clip
4. **Optional reranking**: Generate multiple candidates and keep the best per CLAP/Judge scores for higher quality at the cost of latency

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- A **Linux x86_64 host with a CUDA GPU**, 24 GB VRAM minimum (see platform / hardware notes below)
- A HuggingFace account with access to the `facebook/sam-audio-*` collection approved (checkpoints are gated); the example ships with `sam-audio-small`
- A HuggingFace token available to the process (`hf auth login` or `HF_TOKEN` env var)

> SAM-Audio relies on several Git-only dependencies (`dacvae`, `imagebind`, `perception-models`, a CLAP fork). The example uses model-compose's `virtualenv` runtime so those installs stay isolated from your global Python; this is required because SAM-Audio pins `huggingface_hub<2`, `transformers<5`, and `torch<=2.11`, which conflict with the current releases most hosts already have.

> **Platform note**: SAM-Audio pulls in `decord` (via `perception-models`), which only ships wheels for `manylinux2010_x86_64` and `win_amd64`. Installation on Apple Silicon (`macosx_*_arm64`) fails during setup. Windows wheels exist for `decord` but the broader CUDA toolchain targeted by this example assumes Linux. Use a Linux x86_64 host with an NVIDIA GPU.

> **Hardware note**: SAM-Audio loads a DiT separator plus PE-AV, ImageBind, CLAP, RoBERTa, and DAC-VAE sibling encoders. Even `sam-audio-small` needs **~22 GB VRAM** on top of the CUDA runtime, so the example pins `precision: float16` and sets `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` to fit on a single 24 GB card. `sam-audio-large` does not fit on 24 GB; use it only on ≥ 48 GB GPUs.

### Why Language-Queried Separation

Traditional music source separation splits a mixture into fixed stems (vocals / drums / bass / other). Audio source separation generalises this to **any** sound you can describe:

- **Sound design clean-up**: Pull out a specific effect (rain, applause, rotor noise) from field recordings or film mixes
- **Dataset curation**: Isolate a target sound class for downstream model training
- **Accessibility / translation**: Attenuate background music or SFX from spoken content prior to ASR
- **Creative remixing**: Keep only the sound you want and discard the mix

Note: SAM-Audio returns *unmixed audio*, not time labels. If you only need event boundaries, use a detection-oriented task instead.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   # Basic language-queried separation. `output_only=true` is required because
   # the workflow returns the WAV as a streaming body.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/your/clip.mp3" \
     -F "input={\"audio\": \"@audio\", \"prompt\": \"thunder\"}" \
     -F "output_only=true" \
     -o target.wav

   # Higher-quality separation (span prediction + candidate reranking)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/your/clip.mp3" \
     -F "input={\"audio\": \"@audio\", \"prompt\": \"car honking\", \"predict_spans\": true, \"reranking_candidates\": 8}" \
     -F "output_only=true" \
     -o target.wav
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an audio file (MP3, WAV, FLAC, etc.)
   - Enter a short noun-phrase or verb-phrase describing the target sound (lowercase, e.g. `thunder`, not `Thunder can be heard in the background`)
   - Optionally enable `predict_spans` and raise `reranking_candidates`
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   # Basic language-queried separation
   model-compose run audio-source-separation-with-sam-audio --input '{
     "audio": "/path/to/your/clip.mp3",
     "prompt": "thunder"
   }'

   # With span prediction and reranking
   model-compose run audio-source-separation-with-sam-audio --input '{
     "audio": "/path/to/your/clip.mp3",
     "prompt": "car honking",
     "predict_spans": true,
     "reranking_candidates": 8
   }'
   ```

## Component Details

### Audio Source Separation Model Component (Default)

The `separator` component loads SAM-Audio-Small locally and exposes the separation action. Key YAML keys:

- `prompt` — natural-language description of the target sound. Lowercase noun-/verb-phrase form matches the training distribution; use `thunder`, not a full sentence.
- `params.predict_spans` — when `true`, SAM-Audio auto-detects when the target sound occurs. Especially useful for non-ambience events (claps, honks). Costs extra latency and VRAM.
- `params.reranking_candidates` — generate N candidate separations and pick the best per internal rankers. `1` is fastest; `4-8` yields markedly cleaner output on hard inputs.
- `params.sample_rate` — override the sample rate of the returned audio. Defaults to the model's native rate (48 kHz).

The component also accepts (not shown in this example):

- `spans` — explicit time ranges where the target sound occurs. Each entry is `{start, end}` in seconds, with optional `polarity: positive | negative` — a positive span marks where the target is; a negative span actively suppresses the model there. Unspecified regions are left neutral.
- `visual` — a `{video, mask}` pair for visual prompting: a video clip plus a binary mask (same frame count) that isolates the visual object whose sound should be separated. Use the `*-tv` variants (`facebook/sam-audio-large-tv`) for this mode.

### Alternative Models

Three size tiers plus visual-tuned variants are available:

| Model | Variant | Best for |
|---|---|---|
| `facebook/sam-audio-small` | base | Fastest; lower VRAM — used in this example |
| `facebook/sam-audio-base` | base | Balanced |
| `facebook/sam-audio-large` | base | Best general quality; needs ≥ 48 GB VRAM |
| `facebook/sam-audio-*-tv` | tv | Better target correctness and visual prompting |

Swap the `model` key in the YAML to try a different one. All four variants are gated under the same HuggingFace collection, so a single access request covers them.

## Troubleshooting

- **"The model repo is gated"** on first run: request access on the HuggingFace page for the model and make sure your token is loaded (`hf auth login` or `HF_TOKEN`).
- **CUDA out of memory**: keep `precision: float16` and `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` from the shipped YAML, lower `reranking_candidates` to `1`, and disable `predict_spans`. On a 24 GB card SAM-Audio-Small leaves ~1 GB of headroom, which is the minimum that works. If you still OOM, free the GPU of other processes or move to a larger card.
- **Prompt returns silence / noise**: rephrase to a short lowercase noun phrase ("thunder" instead of "a thunderclap"). Enabling `predict_spans=true` often helps with short, non-ambience sounds.
- **"Streaming output requires output_only=true"**: the workflow returns the WAV body as a stream; pass `output_only=true` on the API request (shown in the examples) or use the CLI/WebUI which handle it automatically.
- **MPS / CPU runs fail or stall**: SAM-Audio is only practical on CUDA; its visual encoder and DAC-VAE codec assume a real GPU.
- **First `up` takes 10+ minutes**: model-compose provisions a dedicated virtualenv and downloads SAM-Audio plus its sibling encoders (ImageBind 4.5 GB, PE-AV, CLAP, DAC-VAE, RoBERTa). Subsequent runs reuse the venv and HuggingFace cache.
