# PiDiNet Edge Detection Model Task Example

This example demonstrates model-based soft-edge detection using the PiDiNet (Pixel Difference Network) family in model-compose. The workflow emits a single-channel edge map suitable as a ControlNet softedge conditioning input for image or video generation.

## Overview

PiDiNet is a compact edge detector introduced by Su et al. at ICCV 2021. ControlNet distributes it under the `lllyasviel/Annotators` repository as the "Table 5" variant and uses it interchangeably with HED for softedge conditioning.

Why pick PiDiNet over the HED or Lineart siblings in this folder:

1. **Weights are tiny** (~2 MB) — HED is ~56 MB, Lineart ~17 MB
2. **Fast on CPU** — dependable fallback when GPU VRAM is tight
3. **Same output contract as HED** — bright pixels = edges on a dark background
4. **No training-specific preprocessing** — RGB in `[0, 1]`

For anime-style line extraction, use the `lineart` sibling example instead.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Python environment with torch, numpy, PIL (automatically managed)
- Internet access for the first run (model download)

### Model Weights

| File                 | Size  | Source                  |
|----------------------|-------|-------------------------|
| `table5_pidinet.pth` | ~2 MB | `lllyasviel/Annotators` |

The checkpoint is cached under the standard HuggingFace cache directory and reused across runs.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/input-image.jpg"
   ```

   **Using Web UI:**
   - Open http://localhost:8081
   - Upload an image
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/input-image.jpg"}'
   ```

## Component Details

- **Architecture**: Pixel-difference convolution network (Su et al., ICCV 2021), Table 5 variant used by `lllyasviel/Annotators`
- **Input preprocessing**: RGB, normalized to `[0, 1]`, default input size 512
- **Output**: Grayscale edge map, bright pixels on dark background

## Customization

### Invert the Output

Flip the convention when your downstream ControlNet expects dark lines on a bright background:

```yaml
action:
  image: ${input.image as image}
  invert: true
```

### Safe Mode

Suppress weak edges that often turn into spurious background texture under ControlNet:

```yaml
action:
  image: ${input.image as image}
  params:
    use_safe_mode: true
```

### Change Input Resolution

The default size is 512 (model native). Raise for sharper details, lower for speed:

```yaml
action:
  image: ${input.image as image}
  params:
    image_size: 768
```

### Feeding Into a ControlNet Workflow

Chain PiDiNet as a preprocessor before a ControlNet-based generator — the `image/base64` output in the default workflow is already ControlNet-ready.

## Troubleshooting

1. **Flat or noisy output**: Enable `use_safe_mode: true` or raise `image_size`
2. **Model download fails**: Check internet connection and HuggingFace cache permissions
3. **Wrong convention downstream**: Add `invert: true` if your ControlNet variant expects dark edges on bright background
