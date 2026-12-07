# BEN2 (ONNX) Image Background Removal Example

This example demonstrates how to use the BEN2 ONNX background-removal model with model-compose's `image-background-removal` task on the `custom` driver (`family: ben2`). The driver loads an ONNX export directly via `onnxruntime` — no torch wheel required.

## Overview

1. **ONNX Hardware Acceleration**: Runs BEN2 via `onnxruntime` with automatic CoreML / CUDA / DirectML / CPU provider selection
2. **Torch-Free**: The `ben2` family driver installs only `onnxruntime` + `numpy`
3. **Automatic Input Size + Dtype Discovery**: The driver reads the fixed input shape and dtype from the ONNX graph, so fp16 (default onnx-community export) and fp32 custom exports both work
4. **min/max Alpha Rescale**: BEN2's output isn't bounded; the driver rescales each image's mask so the darkest pixel becomes 0 and the brightest becomes 1
5. **No External APIs**: Fully offline after the first model download

## When to Pick BEN2 vs BiRefNet

| Feature | BEN2 | BiRefNet |
|---|---|---|
| Primary strength | Portraits, people, general matting | Dichotomous salient-object masks |
| Speed | Fast (1024 fp16) | Depends on export (512/1024/2048) |
| Edge quality on hair / fur | Good | Excellent (matting-grade variants exist) |
| Export size | ~220 MB fp16 | ~115 MB fp16 / ~224 MB fp32 (Lite) |

Try BEN2 first for people/product shots; swap in `family: birefnet` if you need finer hair/fur edges.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Sufficient RAM for BEN2 inference (8GB+ recommended)
- The appropriate `onnxruntime` wheel for your platform (auto-managed)

### Environment Configuration

Navigate to this example directory:
```bash
cd examples/model-tasks/image-background-removal/ben2
```

No additional environment configuration required — model and dependencies are managed automatically on first run.

## How to Run

```bash
model-compose up
```

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "image=@/path/to/your/input-image.jpg" \
  -F "format=cutout"
```

Web UI: http://localhost:8081

## Component Details

- **Type**: Model component with `image-background-removal` task, `custom` driver, `ben2` family
- **Model**: `onnx-community/BEN2-ONNX` (`onnx/model_fp16.onnx`, ~220 MB fp16)
- **Base model**: `PramaLLC/BEN2` (Apache-2.0) — Background Erase Network 2
- **Preprocessing**: Resize to the ONNX graph's fixed square input (1024×1024 for this export) with LANCZOS, ImageNet mean/std normalization
- **Output format**: `cutout` (RGBA transparent background) or `mask` (single-channel grayscale)

## Apple Silicon

CoreML provider is selected automatically for `device: auto`. If the fp16 export triggers CoreML issues, fall back to CPU:

```yaml
component:
  ...
  device: cpu
```

## Output Format

| Format | Behavior |
|---|---|
| `cutout` (default) | RGBA image with the input RGB plus the predicted alpha matte |
| `mask` | Single-channel grayscale image of the alpha matte, resized back to the input dimensions |
