# Image-Text Scoring Model Task Example (SigLIP)

This example shows how to score image-text alignment with a local SigLIP model via model-compose's built-in `image-text-scoring` task. SigLIP replaces CLIP's softmax contrastive loss with a pairwise sigmoid loss, so its cosine scores are better calibrated for pairwise judgment. Two workflows cover the full matrix: a pairwise SigLIP score and a broadcast ranking that doubles as zero-shot classification.

## Overview

The `image-text-scoring` task runs a SigLIP (or CLIP) model's forward pass and returns dense scores — cosine similarity, optional pre-softmax logits, and optional softmax probabilities — rather than embeddings. The scoring mode is picked automatically from the input shapes:

- `pairwise` — one image × one caption (or N × N). One cosine per pair.
- `texts_to_image` — one image × many captions. One cosine per caption; softmax ranks the captions.
- `images_to_text` — many images × one caption. One cosine per image; softmax ranks the images.

Mismatched lengths (for example, 2 images × 3 captions) raise an error.

## Why SigLIP (vs CLIP)

- **Calibrated pairwise scores**: SigLIP's sigmoid loss decouples pair judgments from the rest of the batch, so the cosine is directly interpretable as "does this image match this text?" rather than "is this the best match in the batch?".
- **Stronger single-pair thresholds**: A SigLIP cosine around 0 is a meaningful decision boundary — lower-quality pairs sit clearly below 0, higher-quality clearly above. Classic CLIP cosines bunch near zero and only separate after softmax.
- **Trained at higher resolution**: The base SigLIP checkpoint used here reads 256-px inputs (and `-384` variants go to 384 px), which generally helps small-object recognition over CLIP ViT-B/32's 224-px input.

Pick SigLIP for CLIPScore-style quality gates and zero-shot classification where the raw cosine needs to be comparable across different images. Pick CLIP when you need the ecosystem (OpenCLIP checkpoints, LAION-style training recipes).

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources for SigLIP (recommended: 8GB+ RAM, GPU optional)
- Python environment with `transformers` and `torch` (managed automatically)

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/image-text-scoring/siglip
   ```

2. No additional environment configuration required — the model is downloaded and cached automatically on first run.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run workflow 1 — SigLIP score (pairwise):**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "workflow_id": "siglip-score",
       "input": {
         "image": "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
         "text": "a photo of a cat"
       }
     }'
   ```

   **Using CLI:**
   ```bash
   model-compose run siglip-score --input '{
     "image": "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
     "text": "a photo of a cat"
   }'
   ```

   Returns a single scalar cosine such as `{"cosine": 0.12}`.

3. **Run workflow 2 — Rank candidates (broadcast):**

   One image × many captions (ranks the captions):
   ```bash
   model-compose run rank-candidates --input '{
     "image": "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
     "text": [
       "a photo of a cat",
       "a photo of a dog",
       "a photo of a car",
       "a photo of a bowl of fruit"
     ]
   }'
   ```

   Returns a list of cosines plus softmax probabilities across the captions, so the highest-softmax caption is the model's zero-shot label.

   Many images × one caption (ranks the images) — same workflow, flip the shape:
   ```bash
   model-compose run rank-candidates --input '{
     "image": [
       "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
       "https://images.unsplash.com/photo-1518717758536-85ae29035b6d",
       "https://images.unsplash.com/photo-1552053831-71594a27632d"
     ],
     "text": "a photo of a cat"
   }'
   ```

   Returns one cosine per image and a softmax across images.

   **Using Web UI:** open http://localhost:8081, pick the workflow, and enter the inputs.

## Component Details

### Image-Text Scoring Model Component

- **Type**: Model component with `image-text-scoring` task
- **Driver**: `huggingface`
- **Architecture**: `siglip`
- **Model**: `google/siglip-base-patch16-256`
- **Shared model, two actions**:
  - `score` — pairwise shape; returns scalar `cosine`
  - `rank` — broadcast shape; returns list `cosine` plus softmax probabilities

### Model Information: SigLIP Base/16-256

- **Developer**: Google Research
- **Backbone**: ViT-B/16 image encoder + 12-layer text transformer
- **Loss**: Sigmoid pairwise (unlike CLIP's softmax contrastive)
- **Input resolution**: 256 × 256
- **License**: Apache-2.0

## Workflow Details

### Workflow 1 — "SigLIP score (pairwise)"

Single image + single caption → scalar cosine.

#### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | One image (URL, path, or base64) |
| `text` | text | Yes | One caption |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `cosine` | number | Cosine similarity between the image and caption (−1 to 1). |

### Workflow 2 — "Rank candidates (broadcast)"

Many-on-one-side scoring. The task automatically picks `texts_to_image` or `images_to_text` from input lengths.

#### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image \| image[] | Yes | One image or a list of images. |
| `text` | text \| text[] | Yes | One caption or a list of captions. Exactly one side must be length 1 for broadcast; equal-length lists trigger pairwise instead. |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `cosine` | number[] | One cosine per candidate on the "many" side. |
| `softmax` | number[] | Softmax probabilities across the "many" side; the highest-probability index is the top-ranked candidate. |

#### Scoring Mode Matrix

| `image` length | `text` length | Mode | Score shape |
|----------------|---------------|------|-------------|
| 1 | 1 | `pairwise` | scalar cosine |
| N | N | `pairwise` | one cosine per pair |
| 1 | N (>1) | `texts_to_image` | cosine list + softmax across captions |
| N (>1) | 1 | `images_to_text` | cosine list + softmax across images |
| N (>1) | M (>1), N ≠ M | error | — |

## System Requirements

### Minimum Requirements

- **RAM**: 8GB (recommended 16GB+)
- **VRAM**: Optional; 4GB+ GPU speeds up batched scoring significantly
- **Disk Space**: ~800MB for the SigLIP Base/16-256 checkpoint
- **CPU**: Multi-core processor (4+ cores recommended)
- **Internet**: Required for the one-time model download

### Performance Notes

- First run downloads the model (~800MB)
- CPU inference is fine for the pairwise workflow; batched ranking benefits from GPU
- Image preprocessing (resize to 256×256) is slightly heavier than CLIP ViT-B/32's 224×224

## Customization

### Using a Larger SigLIP Checkpoint

Swap in a larger checkpoint for better accuracy at the cost of latency and VRAM:

```yaml
components:
  - id: scorer
    type: model
    task: image-text-scoring
    driver: huggingface
    architecture: siglip
    model: google/siglip-large-patch16-384   # higher accuracy, slower
```

### Switching to SigLIP 2

SigLIP 2 keeps the same architecture family and is a drop-in config change:

```yaml
components:
  - id: scorer
    type: model
    task: image-text-scoring
    driver: huggingface
    architecture: siglip
    model: google/siglip2-base-patch16-256
```

### Zero-Shot Classification Prompt Template

Captions in the "a photo of a {label}" template score markedly better than bare labels; SigLIP is slightly more robust to template choice than CLIP but the same guidance applies.

### Returning the Raw Logit

SigLIP's cosines span a wider range than CLIP's; the pre-softmax logit (cosine × logit_scale + bias) is even wider if you want a stretched signal for thresholding:

```yaml
params:
  return_logit: true
```

## Troubleshooting

### Common Issues

1. **Length mismatch error** — the two input lists have different lengths and neither is 1. Either make the lengths match (pairwise) or set one side to a single element.
2. **Model Download Fails** — check internet connection and disk space.
3. **Lower-than-expected cosine** — SigLIP cosines sit in roughly [−0.2, 0.5] for natural images, with 0 as a decision boundary. Use that cutoff rather than CLIP's near-zero norm.
4. **Softmax looks flat on broad topics** — use the "a photo of a {label}" template, or switch to the `-384` or `large` checkpoint.

### Performance Optimization

- **GPU**: Set `device: cuda:0` (or `mps` on Apple Silicon) for significantly faster inference
- **Batch Size**: The huggingface driver batches scoring jobs automatically; keep candidates in one call rather than N calls
- **Model Size**: Base/16-256 is the latency-friendly default; move to `large-patch16-384` for best accuracy

## Comparison with CLIP

| Feature | SigLIP | CLIP |
|---------|--------|------|
| Loss | Sigmoid (pairwise) | Softmax (contrastive) |
| Raw cosine interpretability | Calibrated per pair | Only meaningful relative to batch |
| Threshold stability | Yes (around 0) | No (varies per image) |
| Best for | CLIPScore-style gates, cross-image comparison | Ecosystem compatibility, OpenCLIP checkpoints |

For single-pair quality gates and cross-image score comparisons, SigLIP is the stronger default. The `clip` example in this repo keeps CLIP available for parity.
