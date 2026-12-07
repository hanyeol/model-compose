# Depth Estimation Example (DPT-Large)

This example generates a monocular depth map from an input image using Intel's DPT-Large (Dense Prediction Transformer), exposed through model-compose's built-in depth-estimation task.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run DPT-Large (recommended: 8GB+ RAM, GPU preferred)
- Internet connection for the initial model download (~1.4 GB)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/your/input-image.jpg" \
     -o depth.png
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Upload an input image
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/input-image.jpg"}'
   ```

## Component Details

- **Model**: [Intel/dpt-large](https://huggingface.co/Intel/dpt-large)
- **Architecture**: `dpt` (Dense Prediction Transformer, ViT-Large backbone + DPT head, ~343M parameters)
- **Approach**: Transformer-based monocular depth estimation trained on MIX-6 (1.4M images)
- **Output**: Single-channel relative depth map; nearer pixels brighter by default
- **License**: Apache-2.0

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `image` | image | Yes | Input RGB image (JPEG, PNG, etc.) |

### Output

A grayscale depth map image. Set `invert: true` on the component action to swap the depth polarity for ControlNet depth conditioning that expects farther pixels to be brighter.

## Tips

- **ControlNet depth**: The default output (nearer = brighter) matches most Stable Diffusion ControlNet depth models with `invert: false`; flip the flag only when your target expects the opposite convention.
- **Smaller variant**: Use `Intel/dpt-hybrid-midas` for a lighter DPT backbone when VRAM is tight.
- **Newer alternative**: For sharper boundaries and better zero-shot generalization, consider the Depth Anything V2 example in the sibling directory.
- **Resolution**: DPT-Large resizes inputs to 384x384 internally; feeding huge images wastes bandwidth without improving output.

## Troubleshooting

- **Flat / washed-out depth**: Verify the input is a natural RGB photo; DPT struggles on pure line-art or extreme stylized renders.
- **Slow first request**: Initial weight download (~1.4 GB) and load can take a minute; subsequent runs reuse the cache.
- **Out of memory**: Fall back to the hybrid variant (`Intel/dpt-hybrid-midas`) or run on CPU by removing GPU selection.
