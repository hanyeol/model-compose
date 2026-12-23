# Face Mesh Recovery Model Task Example (GNM)

This example demonstrates how to recover a dense facial landmark set and head mesh parameters from a single image using model-compose's built-in `face-mesh-recovery` task with Google's **GNM Head Prediction** model, running fully locally after the initial model download.

## Overview

The workflow runs GNM's two-stage pipeline on each input image:

1. **Landmark regression (GLR)** — predicts 729 dense facial landmarks on the image plane, along with optional per-landmark uncertainties (`sigmas`).
2. **Mesh regression (GMR)** — regresses GNM identity, expression, head rotations, and camera-space translation in a single feed-forward pass, using the landmark-driven face crop.
3. **Iterative detection** — an iterative detector derived from the landmark model locates and tightens the face bounding box before cropping; low-confidence detections are dropped.
4. **No External APIs** — fully offline after the first model fetch; checkpoints are cached under model-compose's shared cache root.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Python **≥ 3.12** available on the host (GNM pins `python_requires>=3.12`); model-compose provisions a `virtualenv` runtime for the component so the GNM install is isolated from the host interpreter.
- Internet access on first run (fetches the git repository and GNM checkpoints)
- Optional: a CUDA-capable GPU — the JAX stack GNM uses will run on CPU by default and transparently take advantage of CUDA when present.

### Model Information

GNM (Google's head geometry model) ships two public prediction stacks that this example invokes:

| Model | Preset           | Role                                                | Notes                                  |
|-------|------------------|-----------------------------------------------------|----------------------------------------|
| GLR   | `vit-large`      | Dense 729-landmark regressor (default)              | Higher accuracy, slower                |
| GLR   | `edge-xxs`       | Lightweight landmark regressor                      | Faster, suitable for edge deployment   |
| GMR   | `vit-large`      | Mesh parameter regressor (identity / expression / pose) | Only variant currently published   |

All checkpoints are downloaded by `gnm.prediction` on first use and cached under `<model-compose cache root>/gnm/prediction/`. Set `model.path:` on the component to override the cache location.

Upstream repo: https://github.com/google/GNM

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

   First launch provisions the virtualenv and installs `google-gnm[predict]` (JAX, optax, ai-edge-litert, Pillow, numpy). Subsequent launches reuse the environment.

2. **Run the workflow:**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/face.jpg" \
     -F 'input={"image": "@image"}'
   ```

   **Using Web UI:**
   - Open http://localhost:8081
   - Upload a face image
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/face.jpg"}'
   ```

## Component Details

### GNM Face Mesh Recovery Component

- **Type**: Model component with `face-mesh-recovery` task
- **Driver**: `custom`
- **Family**: `gnm`
- **Runtime**: `virtualenv` (required: GNM is git-only and pins Python ≥ 3.12)
- **Backend**: JAX (CPU by default, CUDA when available)
- **Concurrency**: `max_concurrent_count: 1` — the loaded JAX graphs are not thread-safe for concurrent `predict_from_*` calls

### Why a virtualenv runtime?

GNM has no PyPI release and must be installed from git. It also pins a newer Python version than many host interpreters provide, and its `predict` extra pulls a large JAX/optax stack that is best isolated from unrelated components. The `runtime: virtualenv` setting in `model-compose.yml` makes model-compose create and reuse a dedicated venv for this component only.

## Workflow Details

### "GNM Single-Image Head Mesh Recovery" Workflow (Default)

**Description**: Recover dense facial landmarks and GNM Head mesh parameters from a single image.

#### Job Flow

```mermaid
graph TD
    J1((Default<br/>job))
    C1[GNM Face Mesh Recovery<br/>component]

    J1 -.-> C1
    C1 -.-> |landmarks + mesh params| J1

    Input((Input)) --> J1
    J1 --> Output((Output))
```

#### Input Parameters

| Parameter                 | Type    | Required | Default | Description                                                              |
|---------------------------|---------|----------|---------|--------------------------------------------------------------------------|
| `image`                   | image   | Yes      | -       | Single input face image (file path, URL, or multipart upload).           |
| `return_landmarks`        | boolean | No       | `true`  | Include the 729 dense landmark image coordinates in the output.          |
| `return_landmark_sigmas`  | boolean | No       | `false` | Include per-landmark predicted uncertainty.                              |
| `return_mesh_params`      | boolean | No       | `true`  | Include GNM identity / expression / rotations / translation.             |
| `return_bounding_box`     | boolean | No       | `true`  | Include the detected face region used for cropping.                      |
| `min_confidence`          | number  | No       | `0.5`   | Minimum detector confidence a face must reach to be returned (0.0–1.0).  |

#### Output Format

| Field             | Type   | Description                                                                 |
|-------------------|--------|-----------------------------------------------------------------------------|
| `landmarks`       | json   | Array of 729 `[x, y]` image-plane landmark coordinates.                     |
| `landmark_sigmas` | json   | Per-landmark predicted uncertainty values (or `null` when not available).   |
| `mesh_params`     | json   | Object with `identity`, `expression`, `rotations`, `translation` vectors.   |
| `bounding_box`    | json   | `{ "x", "y", "width", "height" }` of the detected face region.              |
| `confidence`      | number | Detector confidence score.                                                  |
| `width`           | number | Source image width in pixels.                                               |
| `height`          | number | Source image height in pixels.                                              |

When no face is detected (or all detections fall below `min_confidence`), all face fields are omitted and `faces: []` is returned internally; the workflow's top-level `landmarks` / `mesh_params` / `bounding_box` / `confidence` resolve to empty.

#### Example Output

```json
{
  "landmarks": [[312.4, 198.1], [315.2, 201.8], "..."],
  "landmark_sigmas": null,
  "mesh_params": {
    "identity":    [0.0421, -0.0173, "..."],
    "expression":  [0.0023,  0.0412, "..."],
    "rotations":   [[0.998, -0.012, 0.062], "..."],
    "translation": [0.0025, -0.0071, 0.4812]
  },
  "bounding_box": { "x": 182, "y": 96, "width": 268, "height": 304 },
  "confidence": 0.973,
  "width": 1024,
  "height": 1024
}
```

## Customization

### Switch to the lightweight landmark preset

Trade accuracy for throughput on low-end hardware:

```yaml
component:
  landmark_preset: edge-xxs
  mesh_preset: vit-large
```

### Override the cache directory

GNM writes checkpoints under `<model-compose cache root>/gnm/prediction/` by default. Point it at a shared disk or pre-populated cache:

```yaml
component:
  model:
    path: /mnt/models/gnm
```

### Raise the confidence threshold

Reject marginal detections (useful when feeding downstream renderers that expect reliable mesh params):

```yaml
action:
  min_confidence: 0.8
```

### Trim the response

Drop fields you don't consume to shrink the payload:

```yaml
action:
  return_landmarks: false
  return_landmark_sigmas: false
  return_mesh_params: true
  return_bounding_box: true
```

## Troubleshooting

### Common Issues

1. **"Could not find a version that satisfies the requirement python>=3.12"** — the host Python is too old for the virtualenv runtime. Install Python 3.12+ system-wide (e.g. via `pyenv`) before running `model-compose up`.
2. **First run hangs on JAX / ai-edge-litert install** — the predict extra downloads large wheels; allow several minutes on first launch and verify network egress.
3. **Empty result with no error** — the detector found no face above `min_confidence`. Lower the threshold or verify the image contains an upright, reasonably framed face.
4. **GPU not used even though CUDA is available** — JAX requires the matching `jaxlib` build; see JAX's install matrix and ensure the GPU-enabled wheel is present in the component's virtualenv.
5. **Out of memory with `vit-large`** — switch `landmark_preset` to `edge-xxs`; the mesh regressor variant currently has no lighter option.

## About the Output

- **Landmarks** are returned in image-pixel coordinates (`(x, y)` with origin at the top-left corner).
- **Mesh parameters** are GNM's compact head representation. They are *coefficients* for GNM's shape and expression basis, not a triangle mesh — reconstruct the mesh with GNM's own evaluator using these coefficients if you need vertices.
- **Bounding box** describes the detector's tightened face region (post iterative refinement), not the GMR crop; the GMR crop is derived from this box internally using GMR's own expansion factor.
