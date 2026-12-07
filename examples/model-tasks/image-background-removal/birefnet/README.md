# BiRefNet (ONNX) Image Background Removal Example

This example demonstrates how to use the BiRefNet ONNX background-removal model with model-compose's `image-background-removal` task on the `custom` driver (`family: birefnet`). The driver loads an ONNX export directly via `onnxruntime` — no torch wheel required.

## Overview

1. **ONNX Hardware Acceleration**: Runs BiRefNet via `onnxruntime` with automatic CoreML / CUDA / DirectML / CPU provider selection
2. **Torch-Free**: The `birefnet` family driver installs only `onnxruntime` + `numpy`, avoiding the full PyTorch stack that the HuggingFace driver pulls in
3. **Automatic Input Size Discovery**: The driver reads the ONNX graph's fixed input shape (e.g. 512×512 for the onnx-community Lite export) so Lite and HR-matting exports share the same driver
4. **No External APIs**: Fully offline after the first model download
5. **Standard Preprocessing**: ImageNet mean/std normalization and the sigmoid activation are applied by the driver

## How It Compares to the HuggingFace Driver

| Feature | `driver: custom, family: birefnet` (this example) | `driver: huggingface` |
|---|---|---|
| Runtime | onnxruntime only | transformers + torch + torchvision |
| Install size | Small (~onnxruntime + numpy) | Large (~torch + transformers + timm + kornia) |
| Model source | Prebuilt `.onnx` file | Full HuggingFace snapshot (.safetensors + Python code) |
| Hardware acceleration | CoreML / CUDA / DirectML (via onnxruntime EP) | CUDA / MPS / CPU (via torch) |

Pick this `custom` family on servers where you want a lean deployment without PyTorch; pick `huggingface` when you already have a torch-based stack.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Sufficient RAM for BiRefNet inference (8GB+ recommended)
- The appropriate `onnxruntime` wheel for your platform (auto-managed)

### Environment Configuration

Navigate to this example directory:
```bash
cd examples/model-tasks/image-background-removal/birefnet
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

- **Type**: Model component with `image-background-removal` task, `custom` driver, `birefnet` family
- **Model**: `onnx-community/BiRefNet_lite-ONNX` (`onnx/model.onnx`, ~224 MB fp32 or `onnx/model_fp16.onnx` ~115 MB fp16)
- **Base model**: `ZhengPeng7/BiRefNet_lite` (MIT) — Bilateral Reference U-Net
- **Preprocessing**: Resize to the ONNX graph's fixed square input (512×512 for this export) with BILINEAR, ImageNet mean/std normalization
- **Output format**: `cutout` (RGBA transparent background) or `mask` (single-channel grayscale)

### Model Variants

| Variant | Repo / File | Input size | Notes |
|---|---|---|---|
| Lite | `onnx-community/BiRefNet_lite-ONNX` · `onnx/model.onnx` | 512×512 | Fast, fp32 |
| Lite fp16 | `onnx-community/BiRefNet_lite-ONNX` · `onnx/model_fp16.onnx` | 512×512 | Half-size weights; fp16 math in some providers |

Any BiRefNet ONNX export with a static NCHW input of `[1, 3, H, H]` works — the driver reads `H` from the graph.

## Apple Silicon

CoreML provider is selected automatically for `device: auto`. If a specific BiRefNet export triggers a CoreML runtime error, fall back to CPU explicitly:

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
