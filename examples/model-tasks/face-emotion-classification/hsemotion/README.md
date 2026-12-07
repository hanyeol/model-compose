# Face Emotion Classification (HSEmotion) Example

This example demonstrates how to classify a face crop's dominant expression using the HSEmotion ONNX model (EfficientNet-B0 trained on AffectNet-8), exposed through model-compose's `face-emotion-classification` task with the `custom` driver (`family: hsemotion`).

## Overview

1. **ONNX Hardware Acceleration**: Runs HSEmotion via `onnxruntime` with automatic CoreML / CUDA / DirectML / CPU provider selection
2. **Torch-Free**: The `hsemotion` family driver installs only `onnxruntime` + `numpy`
3. **AffectNet-8 Labels**: Anger, Contempt, Disgust, Fear, Happiness, Neutral, Sadness, Surprise — returned by index-aware label mapping in the driver
4. **Single-File Download**: The ONNX file is fetched once from the HSEmotion author's GitHub release and cached under the model cache directory
5. **Softmax Applied by the Driver**: The ONNX graph emits raw logits; the driver applies softmax to produce probabilities

## Input Expectation

HSEmotion expects a **tightly cropped face** (224×224 is the native input size, but the driver resizes automatically). For scene-level input, chain this component after a face-detection component and feed each detected crop in.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Enough RAM to run EfficientNet-B0 (the model itself is ~16 MB)
- The appropriate `onnxruntime` wheel for your platform (auto-managed)

### Environment Configuration

Navigate to this example directory:
```bash
cd examples/model-tasks/face-emotion-classification/hsemotion
```

The first run downloads `enet_b0_8_best_afew.onnx` (~16 MB) into `./models/` as configured by the YAML — no additional setup required.

## How to Run

```bash
model-compose up
```

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "image=@/path/to/your/face-crop.jpg"
```

Web UI: http://localhost:8081

## Component Details

- **Type**: Model component with `face-emotion-classification` task, `custom` driver, `hsemotion` family
- **Model**: `enet_b0_8_best_afew.onnx` (HSEmotion EfficientNet-B0, AFEW/AffectNet-8), ~16 MB
- **Source**: https://github.com/HSE-asavchenko/face-emotion-recognition (Apache-2.0)
- **Input**: 224×224 BILINEAR-resized face crop with ImageNet mean/std normalization
- **Output**: AffectNet-8 label + label_id, plus per-class probabilities when `return_probabilities: true`

## Output Format

```json
{
  "label": "Happiness",
  "label_id": 4,
  "probabilities": [0.01, 0.02, 0.00, 0.01, 0.92, 0.02, 0.01, 0.01]
}
```

| Field | Type | Description |
|---|---|---|
| `label` | string | One of AffectNet-8: Anger / Contempt / Disgust / Fear / Happiness / Neutral / Sadness / Surprise |
| `label_id` | int | Index into the AffectNet-8 label list (0..7) |
| `probabilities` | number[8] | Softmax probabilities aligned to the label list; present only when `return_probabilities: true` |

## Troubleshooting

- **Model download fails**: Check GitHub access from the host. The raw asset URL requires `?raw=true` to resolve to the binary file.
- **Low accuracy on full scenes**: Chain this component after a face detector. HSEmotion assumes a tightly cropped face.
- **Unexpected CPU usage**: Verify that CoreML / CUDA provider is selected by checking the debug log for `HSEmotion providers: ...` on model load.
