# Lineart Edge Detection Model Task Example

This example demonstrates anime/illustration-style line extraction using the Lineart family in model-compose. The workflow emits a single-channel line map suitable as a ControlNet lineart conditioning input.

## Overview

Lineart is a ResNet-9 U-Net generator from the Anime2Sketch family, bundled by ControlNet 1.1 under `lllyasviel/Annotators`. Unlike HED and PiDiNet, which produce soft photographic edges, Lineart is trained to output clean illustration-style strokes — the ControlNet 1.1 lineart conditioner expects this exact style.

Why pick Lineart over the HED or PiDiNet siblings in this folder:

1. **Illustration-style strokes** — crisp, continuous lines instead of soft gradient edges
2. **Pre-inverted output** — bright lines on a dark background, matching ControlNet 1.1 lineart
3. **Two variants** — `realistic` for detailed extraction, `coarse` for simplified sketches

For soft photographic edges, use the `hed` or `pidinet` sibling examples instead.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Python environment with torch, numpy, PIL (automatically managed)
- Internet access for the first run (model download)

### Model Weights

| Variant      | Weight file     | Size   | Description               |
|--------------|-----------------|--------|---------------------------|
| `realistic`  | `sk_model.pth`  | ~17 MB | Detailed line extraction  |
| `coarse`     | `sk_model2.pth` | ~17 MB | Simplified lines          |

Both come from `lllyasviel/Annotators` and are cached under the standard HuggingFace cache directory. The driver picks the file based on the component-level `variant:` field; `filename` on `model:` is not needed.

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

- **Architecture**: ResNet-9 U-Net generator (Anime2Sketch / Mukosame), used by ControlNet 1.1 lineart
- **Input preprocessing**: RGB in `[-1, 1]`, default input size 512
- **Output**: Grayscale line map, already inverted so lines are bright on a dark background

## Customization

### Switch Variant

Pick simpler sketch-style lines by switching the variant:

```yaml
component:
  variant: coarse   # loads sk_model2.pth
```

### Invert the Output

Some downstream targets expect the opposite convention (dark lines on bright background):

```yaml
action:
  image: ${input.image as image}
  invert: true
```

### Change Input Resolution

The default size is 512 (model native). Raise for finer lines, lower for speed:

```yaml
action:
  image: ${input.image as image}
  params:
    image_size: 768
```

### Feeding Into a ControlNet Workflow

Chain Lineart before a ControlNet 1.1 lineart generator — the `image/base64` output in the default workflow is already in the right orientation and value range.

## Troubleshooting

1. **Lines look washed out**: Try `variant: coarse` — the realistic variant can produce very fine strokes that disappear after resizing
2. **Model download fails**: Check internet connection and HuggingFace cache permissions
3. **Wrong convention downstream**: Add `invert: true` if your target expects dark lines on bright background
