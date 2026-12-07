# VideoMAE Embedding Example

This example produces a single video-level embedding from an uploaded video with `MCG-NJU/videomae-base`, through model-compose's built-in `video-embedding` task. VideoMAE is a self-supervised masked-autoencoder trained on Kinetics; its encoder captures visual motion into a dense per-token representation that is mean-pooled to a 768-d vector.

## Overview

- **Architecture**: `videomae` (Vision Transformer with tube masking pretraining)
- **Model**: [`MCG-NJU/videomae-base`](https://huggingface.co/MCG-NJU/videomae-base) (~87M parameters)
- **Frames in**: 16 at 224x224 (model native config)
- **Vector out**: 768-d, L2-normalized when `normalize: true` is set
- **License**: CC-BY-NC-4.0 (non-commercial)
- **Best for**: Video-to-video similarity search, action clustering, feature extraction for a downstream classifier

> Unlike X-CLIP (the sibling example), VideoMAE is **not** aligned with a text encoder. The embedding cannot be used for zero-shot "find videos matching this caption" retrieval — for that use case, stay with `xclip`.

## Preparation

- model-compose installed and on your PATH
- ffmpeg installed and on your PATH
- ~400 MB disk for the checkpoint, 4 GB+ RAM; GPU optional
- First run downloads the model from the HuggingFace Hub

## How to Run

Start the controller:

```bash
model-compose up
```

Embed a video via HTTP:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "clip=@/path/to/video.mp4" \
  -F 'input={"video": "@clip"}'
```

Or open the Gradio UI at http://localhost:8081 and upload a video.

## Workflow

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `video` | video (file) | yes | - | Input video |
| `frame_interval` | number | no | 8 | Sample every Nth source frame at extraction time |
| `max_frame_count` | number | no | 32 | Cap on extracted frames before the embedder resamples to 16 |

Output:

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | number[] | 768-d vector (L2-normalized when `normalize: true`) |

## Tips

- VideoMAE-base expects 16 frames per clip; the embedder uniformly resamples whatever ffmpeg emitted to match. Extracting fewer than 16 unique frames still works but causes the embedder to pad by repeating.
- For higher-quality features, swap `model:` to `MCG-NJU/videomae-large` (~305M params) or a Kinetics-400 fine-tuned variant like `MCG-NJU/videomae-base-finetuned-kinetics` — the embedding geometry shifts toward class-separability rather than raw reconstruction.
- The default checkpoint is pretrained-only (no classification head); it's the right choice when you plan to build your own downstream head or run pure similarity search.
- The VideoMAE license is **non-commercial** — check the model card before deploying in a commercial product.
