# Image-Generation Model Task Example (Ming-Image 0.2 Design-Layer)

This example demonstrates how to decompose a design image into editable RGBA layers using inclusionAI's Ming-Image 0.2 Design-Layer, exposed through model-compose's built-in image-generation task.

## Overview

Ming-Image 0.2 Design-Layer is a 6B multimodal diffusion transformer dedicated to **layer decomposition**: given a composed design, it extracts the background and `num_layers` foreground layers as independent RGBA images, ready for animation or re-composition.

It is a different checkpoint from the base `inclusionAI/Ming-Image-0.2-Design` (which handles text-to-image and image-edit instead) — upstream enforces this split with an `inference_profile.json` capability contract. If you need text-to-image or image-edit, see the companion [image-generation-ming-image-design](../image-generation-ming-image-design/) example.

Unlike most text-to-image models in this repository, Ming-Image is **not** a diffusers pipeline — it is a custom `Bailing-MM2` model loaded from a bundled copy of the upstream repo-code modules.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- A CUDA-capable GPU. The upstream release targets single-80 GB GPUs in bfloat16; smaller cards work for 512×512 / 1024×1024 or with `cpu_offload: true` enabled.
- Enough disk space for the 6B checkpoint (~12 GB at bfloat16, plus the processor assets).
- A Python environment where `torch`, `transformers (>= 4.49)`, and `accelerate` can be installed — the first run installs them automatically into an isolated virtualenv.

### Why an Isolated Runtime

Ming-Image ships custom repo-code modeling files (`modeling_bailingmm2.py`, `processing_bailingmm2.py`, …) with no packaging metadata and no transformers version pin. The driver bundles those files and appends the required transformers / diffusers pins to this component's setup requirements, and a dedicated `virtualenv` keeps those pins from shadowing the controller's own transformers install or clashing with other model components in the same compose file.

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/image-generation/ming-image-layer
   ```
2. (Optional) Lower peak VRAM by dropping `width` / `height` to 512×512 at call time, or by setting `cpu_offload: true` in `model-compose.yml`.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```
   > First-time startup creates the virtualenv, installs the dependencies, and downloads ~12 GB of weights. Expect several minutes before the controller reports ready.

2. **Run the workflow:**

   **Using API — layer-decompose:**
   ```bash
   # Returns exactly `num_layers` extracted RGBA layers in front-to-back order.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "output_only=true" \
     -F "input[prompt]=Decompose into background, product, and typography layers" \
     -F "input[image]=@/path/to/design.png" \
     -F "input[num_layers]=4"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Fill in the form and click "Run Workflow".

## Configuration Reference

### Component Fields

| Field                 | Description                                                                 | Default                                      |
|-----------------------|-----------------------------------------------------------------------------|----------------------------------------------|
| `task`                | Must be `image-generation`.                                                 | —                                            |
| `driver`              | Must be `custom`.                                                           | —                                            |
| `family`              | Must be `ming-image`.                                                       | —                                            |
| `preset`              | Must be `layer` for this example (selects the `layer_decompose` checkpoint). | `design`                                    |
| `model`               | Optional checkpoint override; resolved from `preset` when omitted.          | `inclusionAI/Ming-Image-0.2-Design-Layer`    |
| `device`              | Compute device. `cuda` is strongly recommended.                             | `auto`                                       |
| `attn_implementation` | `eager` (default), `sdpa`, or `flash_attention_2`.                          | `eager`                                      |
| `cpu_offload`         | Spread submodules across GPU and CPU to fit single-GPU hosts.               | `false`                                      |

### Action Fields

| Field                     | Description                                                                 | Default |
|---------------------------|-----------------------------------------------------------------------------|---------|
| `prompt`                  | Optional text prompt (upstream accepts empty prompts for general decomposition). | —    |
| `image`                   | Reference design image (required).                                          | —       |
| `width` / `height`        | Output image resolution.                                                    | `1024`  |
| `seed`                    | Random seed; leave unset for a fresh sample per call.                       | (none)  |
| `batch_size`              | Prompts per batch when input is a list or stream.                           | `1`     |
| `params.inference_steps`  | Number of denoising steps.                                                  | `12`    |
| `params.guidance_scale`   | Classifier-free guidance scale (the Design-Layer checkpoint is distilled at 2.0). | `2.0` |
| `params.num_layers`       | Number of RGBA layers to return (front-to-back).                            | `4`     |

## Notes

- **Output shape**: The workflow returns exactly `num_layers` RGBA layers in front-to-back order. The upstream model internally generates one extra composite preview frame; the driver drops it to match the behavior of upstream's CLI.
- **Checkpoint profile**: The driver loads `inference_profile.json` at startup; passing a `generation_edit` checkpoint here fails closed at the first `model.generate` call with `layer-decompose requires a layer_decompose checkpoint`.
- **License**: Ming-Image 0.2 Design-Layer is released under the MIT License. See the model card at https://huggingface.co/inclusionAI/Ming-Image-0.2-Design-Layer for details.
- **Multilingual prompts**: The Bailing-MM2 backbone handles English, Chinese, and Korean prompts natively.

## Shutdown

```bash
model-compose down
```
