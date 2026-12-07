# Face Embedding Model Task Example

This example demonstrates how to extract face identity embeddings using dlib's ResNet recognition model via model-compose's built-in `face-embedding` task, providing offline face vectors suitable for identity verification, clustering, and similarity search.

## Overview

This workflow provides local face embedding extraction that:

1. **Local Face Embedding Model**: Runs dlib's `dlib_face_recognition_resnet_model_v1` locally without external APIs
2. **Identity Vector**: Produces a 128-d L2-normalized embedding representing the dominant face in the image
3. **HOG + Landmark Alignment**: Uses dlib's HOG face detector and the 68-point shape predictor for alignment before embedding
4. **Downstream Ready**: The returned embedding can be fed directly into vector stores or similarity metrics (cosine, L2)
5. **Automatic Model Management**: Loads the dlib landmark predictor and the resnet weights on first run

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- A C++ compiler toolchain (dlib builds a native extension)
- CMake available in your PATH
- Python environment with `dlib` and `Pillow` (installed automatically on first run)

### Model Setup

Both dlib model files are expected under the working directory (or any absolute path you set on `landmark_predictor_path` / `recognition_model_path`):

```
shape_predictor_68_face_landmarks.dat
dlib_face_recognition_resnet_model_v1.dat
```

Both are distributed from the official dlib release on sourceforge / dlib.net. If you want a lighter landmark model, the 5-point predictor (`shape_predictor_5_face_landmarks.dat`) also works — set `landmark_type: 5_point` and update `landmark_predictor_path` accordingly.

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
- **Family**: `dlib`
- **Models**:
  - Landmark predictor: `shape_predictor_68_face_landmarks.dat`
  - Recognition: `dlib_face_recognition_resnet_model_v1.dat`
- **Features**:
  - Native HOG face detector followed by 68-point landmark alignment
  - 128-d identity embedding
  - L2-normalization enabled by default
  - Serial execution (`max_concurrent_count: 1`) to bound CPU/memory

### Model Information: dlib ResNet face recognition
- **Developer**: Davis King (dlib)
- **Backbone**: ResNet-29 (metric learning)
- **Embedding Dimension**: 128
- **Reported LFW Accuracy**: ~99.38%
- **License**: Boost Software License 1.0

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `face_image` | image | Yes | - | Input image containing at least one face |
| `upsampling` | int | No | 1 | Number of pyramid upsamples before HOG detection; raise for small faces |
| `detection_threshold` | float | No | 0.0 | Minimum HOG detection confidence (dlib uses signed scores; 0 means "accept all detections") |
| `num_jitters` | int | No | 1 | Number of re-samples used when encoding; higher = more accurate, slower |
| `landmark_type` | string | No | `68_point` | Landmark predictor: `68_point` or `5_point` |
| `normalize_embeddings` | bool | No | true | L2-normalize the output embedding |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `embedding` | json (number[]) | 128-d identity embedding vector of the dominant face |

## Troubleshooting

### Common Issues

1. **`dlib` install fails**: Ensure CMake and a C++ compiler are installed (`xcode-select --install` on macOS, `build-essential` + `cmake` on Debian/Ubuntu)
2. **No face detected**: Raise `upsampling` for small faces; verify the subject is frontal and clearly visible
3. **Model file not found**: Place `shape_predictor_68_face_landmarks.dat` and `dlib_face_recognition_resnet_model_v1.dat` in the working directory, or set absolute paths in `model-compose.yml`
4. **Slow encoding**: Lower `num_jitters` (default 1); each jitter is a separate forward pass

### Similarity Thresholds

dlib's canonical identity threshold is **0.6 L2 distance** between normalized embeddings. Equivalent cosine thresholds:

- `cosine > 0.82`: same person (high confidence)
- `cosine 0.70 – 0.82`: same person (medium confidence)
- `cosine < 0.70`: different person

## Related Examples

- `face-embedding/insightface`: Heavier ArcFace backbone with 512-d embeddings
- `face-embedding/facenet`: FaceNet / Inception-ResNet-v1 trained on VGGFace2
