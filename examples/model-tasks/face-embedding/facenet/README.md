# Face Embedding Model Task Example

This example demonstrates how to extract face identity embeddings using FaceNet (Inception-ResNet-v1) via model-compose's built-in `face-embedding` task, providing offline face vectors suitable for identity verification, clustering, and similarity search.

## Overview

This workflow provides local face embedding extraction that:

1. **Local Face Embedding Model**: Runs `facenet-pytorch`'s `InceptionResnetV1` locally without external APIs
2. **Identity Vector**: Produces a 512-d L2-normalized embedding representing the dominant face in the image
3. **MTCNN Alignment**: Detects and aligns faces with MTCNN before feeding them to the embedding network
4. **Downstream Ready**: The returned embedding can be fed directly into vector stores or similarity metrics (cosine, L2)
5. **Automatic Model Management**: Downloads the VGGFace2 pretrained weights on first run and caches them

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- A working PyTorch installation (CPU or GPU)
- Python environment with `facenet-pytorch`, `torch`, and `Pillow` (installed automatically on first run)
- Internet access on the first run for the one-time weights download

### Model Setup

`facenet-pytorch` downloads the `vggface2` pretrained weights on first use and caches them under the user's torch hub cache (`~/.cache/torch/checkpoints/`). No manual setup is required.

To switch pretraining corpus, set `version: casia-webface` in the component block. The two options available are `vggface2` (default) and `casia-webface`.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.jpg" \
     -F 'input={"face_image": "@face"}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload a `face_image` containing at least one face
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"face_image": "/path/to/face.jpg"}'
   ```

## Component Details

### Face Embedding Model Component
- **Type**: Model component with `face-embedding` task
- **Family**: `facenet`
- **Pretraining**: `vggface2`
- **Features**:
  - MTCNN face detection and alignment before embedding
  - 512-d identity embedding at 160×160 input resolution
  - L2-normalization enabled by default
  - Serial execution (`max_concurrent_count: 1`) to keep GPU memory bounded

### Model Information: FaceNet (Inception-ResNet-v1)
- **Developer**: `facenet-pytorch` (Tim Esler) — PyTorch port of the original FaceNet
- **Backbone**: Inception-ResNet-v1
- **Pretraining Corpus**: VGGFace2 (default) or CASIA-WebFace
- **Embedding Dimension**: 512
- **Reported LFW Accuracy**: ~99.65% (VGGFace2)
- **License**: MIT

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `face_image` | image | Yes | - | Input image containing at least one face |
| `normalize_embeddings` | bool | No | true | L2-normalize the output embedding |

#### Component-Level Parameters

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `version` | string | `vggface2` | Pretraining corpus: `vggface2` or `casia-webface` |
| `params.image_size` | int | 160 | Square input size in pixels used by FaceNet |
| `params.prewhiten` | bool | true | Prewhiten inputs before embedding |
| `params.detection_threshold` | tuple(float, float, float) | (0.6, 0.7, 0.7) | MTCNN thresholds for P-Net / R-Net / O-Net |
| `params.scale_factor` | float | 0.709 | MTCNN image pyramid scale factor |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json (number[]) | 512-d identity embedding vector of the dominant face |

## Troubleshooting

### Common Issues

1. **`facenet-pytorch` install fails**: Install a matching `torch` first (CPU or CUDA build), then let pip pull `facenet-pytorch`
2. **No face detected**: Lower the first entry of `params.detection_threshold` (e.g. 0.5) or verify the subject is clearly visible
3. **Weights download fails**: Confirm the host can reach `github.com/timesler/facenet-pytorch/releases`
4. **CUDA out of memory**: Lower `params.image_size` is not supported — reduce concurrency instead (keep `max_concurrent_count: 1`)

### Similarity Thresholds

Because embeddings are L2-normalized, similarity is a dot product:

```python
import numpy as np

def cosine_similarity(a, b):
    return float(np.dot(a, b))
```

Typical thresholds for VGGFace2-pretrained embeddings:

- `> 0.70`: same person (high confidence)
- `0.50 – 0.70`: same person (medium confidence)
- `< 0.50`: different person

## Related Examples

- `face-embedding/insightface`: ArcFace embedding via onnxruntime
- `face-embedding/dlib`: Lightweight dlib ResNet-29, 128-d embeddings
