# Image-Generation Model Task Example (Ming-Image 0.2 Design)

This example demonstrates how to generate, edit, and layer-decompose high-resolution design images using inclusionAI's Ming-Image 0.2 Design, exposed through model-compose's built-in image-generation task.

## Overview

Ming-Image 0.2 Design is a 6B multimodal diffusion transformer specialized for visual design — e-commerce hero images, UI drafts, spatial renders, and web layouts. It ships three generation modes under one checkpoint, and this example wires each of them to its own workflow:

1. **Text-to-Image (`generate`)**: Produces a 2K-level design image from a natural-language prompt. The checkpoint is tuned for 2048×2048 as the production default and 1024×1024 for faster iteration.
2. **Image-Edit (`edit`)**: Rewrites an existing design given a reference image plus an instruction prompt.
3. **Layer-Decompose (`decompose`)**: Splits a design into a base image plus `num_layers` extracted layers, so downstream tools can animate or re-composite the parts independently.

Unlike most text-to-image models in this repository, Ming-Image is **not** a diffusers pipeline — it is a custom `Bailing-MM2` model loaded with `trust_remote_code=True`.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU. The upstream release targets a single 80 GB GPU for the default 2048×2048 workflow in bfloat16; smaller cards work for 1024×1024 or with `cpu_offload: true` enabled.
- Enough disk space for the 6B checkpoint (~12 GB at bfloat16, plus the processor assets).
- A Python environment where `torch`, `transformers (>= 4.49)`, and `accelerate` can be installed — the first run installs them automatically into an isolated virtualenv.

### Why an Isolated Runtime

Ming-Image ships custom repo-code modeling files (`modeling_bailingmm2.py`, `processing_bailingmm2.py`, …) that are loaded with `trust_remote_code=True`. These modules are not pinned to any released transformers version. The driver appends the required pins to this component's setup requirements, and a dedicated `virtualenv` keeps those pins from shadowing the controller's own transformers install or clashing with other model components in the same compose file.

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/image-generation-ming-image-design
   ```
2. (Optional) Lower peak VRAM by dropping `width` / `height` to 1024×1024 at call time, or by setting `cpu_offload: true` in `model-compose.yml`.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup creates the virtualenv, installs the dependencies, and downloads ~12 GB of weights. Expect several minutes before the controller reports ready.

2. **Run the workflows:**

   **Using API — text-to-image (default workflow):**
   ```bash
   # Minimal call — 2048×2048 landing-page hero image.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "Landing page for a productivity app called Flow, soft gradient background, hero illustration of flowing ribbons"}}' \
     -o output.png

   # Faster iteration at 1024×1024 with a pinned seed.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "Minimalist e-commerce banner for a sneaker drop, side profile product shot, bold typography", "width": 1024, "height": 1024, "seed": 42}}' \
     -o output.png
   ```

   **Using API — image-edit:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/edit/runs \
     -F "output_only=true" \
     -F "input[prompt]=Replace the headline with 'Design Faster' and change the gradient to teal/indigo" \
     -F "input[image]=@/path/to/original.png" \
     -o edited.png
   ```

   **Using API — layer-decompose:**
   ```bash
   # Returns the base image followed by `num_layers` extracted layers.
   curl -X POST http://localhost:8080/api/workflows/decompose/runs \
     -F "output_only=true" \
     -F "input[prompt]=Decompose into background, product, and typography layers" \
     -F "input[image]=@/path/to/design.png" \
     -F "input[num_layers]=4"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Pick a workflow tab (`generate`, `edit`, or `decompose`).
   - Fill in the form and click "Run Workflow".

## Configuration Reference

### Component Fields

| Field                 | Description                                                                 | Default            |
|-----------------------|-----------------------------------------------------------------------------|--------------------|
| `task`                | Must be `image-generation`.                                                 | —                  |
| `driver`              | Must be `custom`.                                                           | —                  |
| `family`              | Must be `ming-image`.                                                       | —                  |
| `model`               | Checkpoint reference (default `inclusionAI/Ming-Image-0.2-Design`).         | upstream repo      |
| `device`              | Compute device. `cuda` is strongly recommended.                             | `auto`             |
| `attn_implementation` | `eager` (default), `sdpa`, or `flash_attention_2`.                          | `eager`            |
| `cpu_offload`         | Spread submodules across GPU and CPU to fit single-GPU hosts.               | `false`            |

### Action Fields

| Field                     | Description                                                                 | Default |
|---------------------------|-----------------------------------------------------------------------------|---------|
| `prompt`                  | Text prompt (or list/stream of prompts).                                    | —       |
| `image`                   | Reference image (required for `edit` and `decompose`).                      | —       |
| `width` / `height`        | Output image resolution.                                                    | `2048`  |
| `num_return_images`       | Number of images returned per prompt (replicated with staggered seeds).     | `1`     |
| `seed`                    | Random seed; leave unset for a fresh sample per call.                       | (none)  |
| `batch_size`              | Prompts per batch when input is a list or stream.                           | `1`     |
| `params.inference_steps`  | Number of denoising steps.                                                  | `12`    |
| `params.guidance_scale`   | Classifier-free guidance scale (the Design checkpoint is distilled at 1.0). | `1.0`   |
| `params.num_layers`       | *(decompose only)* Number of decomposed layers to return alongside the base image. | `1` |

## Notes

- **One image per call**: Ming-Image produces one image per `model.generate` call for `generate` / `edit`. Requesting `num_return_images > 1` makes the driver loop with staggered seeds (`seed`, `seed+1`, …); each extra image is a full forward pass.
- **Layer-decompose output shape**: `decompose` returns `num_layers + 1` images — the first is the base composite, followed by each extracted layer in order.
- **License**: Ming-Image 0.2 Design is released under the MIT License. See the model card at https://huggingface.co/inclusionAI/Ming-Image-0.2-Design for details.
- **Multilingual prompts**: The Bailing-MM2 backbone handles English, Chinese, and Korean prompts natively.

## Shutdown

```bash
model-compose down
```
