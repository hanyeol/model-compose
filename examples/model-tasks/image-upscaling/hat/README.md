# HAT Image Upscaling Model Task Example

This example demonstrates how to use the HAT (Hybrid Attention Transformer) ONNX super-resolution model with model-compose's built-in `image-upscaling` task, providing fully offline, high-quality transformer-based image upscaling.

## Overview

This workflow provides local image upscaling that:

1. **ONNX Hardware Acceleration**: Runs the HAT transformer model via `onnxruntime` with automatic CoreML / CUDA / DirectML / CPU provider selection
2. **Transformer-based Super-Resolution**: HAT activates more pixels per attention step than CNN-based upscalers, producing sharper textures than ESRGAN variants at the cost of more compute
3. **Automatic Model Management**: Downloads and caches the ONNX weights automatically on first use
4. **No External APIs**: Completely offline image processing after the first download
5. **Automatic Tiling**: The driver reads the ONNX export's static input shape and tiles larger images accordingly, so any input size works

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources for running HAT (recommended: 8GB+ RAM; GPU preferred but CPU works)
- A working `onnxruntime` distribution (automatically installed on first use)

### Why HAT over ESRGAN variants

HAT is slower than Real-ESRGAN but typically produces finer texture detail and fewer "painted" artifacts on natural photos. Pick HAT when visual quality matters more than throughput; pick Real-ESRGAN when you need speed.

**Benefits of HAT:**
- **Texture Fidelity**: Hybrid self-attention preserves high-frequency details Real-ESRGAN tends to smooth over
- **Fewer GAN artifacts**: Transformer attention produces cleaner edges on text, line art, and architectural scenes
- **Stable across content types**: Natural photos, screenshots, and illustrations all benefit without model swapping

**Trade-offs:**
- **Slower inference**: Attention is heavier than the convolutional backbones in Real-ESRGAN
- **Fixed input shape per export**: The ONNX graph has static spatial dimensions (e.g. 192×192 → 768×768 for Maho's x4 export); larger images are tiled automatically
- **No fp16 support**: Running the model in fp16 produces NaN pixels; only fp32 is safe
- **Higher memory**: Per-tile memory use is higher than CNN-based upscalers

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/image-upscaling/hat
   ```

2. No additional environment configuration required - model and dependencies are managed automatically.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg"
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your input parameters
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run image-upscaling-hat --input '{"image": "/path/to/your/low-resolution-image.jpg"}'
   ```

## Component Details

### HAT Upscaling Model Component (Default)
- **Type**: Model component with `image-upscaling` task, `custom` driver, `hat` family
- **Purpose**: Local, transformer-based image super-resolution
- **Model**: `MahoCommerce/Real_HAT_GAN_sharper-ONNX` (`onnx/model.onnx`, ~161 MB)
- **Architecture**: HAT (Hybrid Attention Transformer) — hybrid channel + window attention
- **Features**:
  - Scale and tile size are read from the ONNX graph; no manual configuration needed
  - Automatic tiling with padded borders for arbitrary input sizes
  - Automatic ONNX provider selection (CoreML on Apple Silicon, CUDA / DirectML / CPU elsewhere)
  - Automatic model downloading and caching

### Model Information: HAT Sharper

- **Developers**: Xiangyu Chen, Xintao Wang, Jiantao Zhou, Yu Qiao, Chao Dong (XPixelGroup)
- **ONNX Export**: MahoCommerce — fp32, opset 17, static 1×3×192×192 input → 1×3×768×768 output (4×)
- **Strengths**: Text, line art, natural textures; preserves detail that GAN upscalers smooth over
- **Input/Output**: RGB images, maintains aspect ratio
- **License**: Apache 2.0 (model and ONNX export)

## Workflow Details

### "Upscale Image with HAT" Workflow (Default)

**Description**: Enhance image resolution using the HAT super-resolution transformer.

#### Job Flow

This example uses a simplified single-component configuration without explicit jobs.

```mermaid
graph TD
    %% Default job (implicit)
    J1((Default<br/>job))

    %% Component
    C1[HAT Upscaling Model<br/>component]

    %% Job to component connections
    J1 -.-> C1
    C1 -.-> |upscaled image| J1

    %% Input/Output
    Input((Input)) --> J1
    J1 --> Output((Output))
```

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `image` | image | Yes | - | Input image file to upscale (JPEG, PNG, etc.) |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| - | image | Upscaled image at the ONNX export's native scale (4× for Maho's export) |

## System Requirements

### Minimum Requirements
- **RAM**: 8GB (recommended 16GB+ for large inputs)
- **VRAM**: 4GB GPU memory (optional; CPU works, just slower)
- **Disk Space**: 2GB+ for model storage and cache
- **CPU**: Multi-core processor (4+ cores recommended)
- **Internet**: Required for initial model download only

### Performance Notes
- First run downloads the ONNX weights (~161 MB)
- Model loading takes a few seconds depending on hardware
- GPU / CoreML providers dramatically speed up inference
- Processing time scales with the number of tiles (roughly input width × height / tile_size²)
- The tile size is set by the ONNX export's static input shape

## Customization

### Tile Padding

Larger padding reduces seam artifacts between tiles at the cost of more inference calls. The default (`tile_pad_size: 24`) is a safe balance for the HAT window size of 16.

```yaml
action:
  image: ${input.image as image}
  params:
    tile_pad_size: 32
```

### Using a Different ONNX Export

If you export HAT yourself (for example from `Real_HAT_GAN_sharper.pth`) and your export uses different input dimensions or a different scale factor, host the resulting `.onnx` on HuggingFace or point `provider: local` at a file on disk. The driver will read the tile size and scale from the ONNX graph automatically. Keep fp32 — HAT is numerically unstable in fp16.

## Troubleshooting

### Common Issues

1. **NaN output or black image**: You are running an fp16 export of HAT. Use the fp32 export above.
2. **Shape mismatch error**: Your ONNX export expects a different input size than `tile_size`. Set `tile_size` to match the export.
3. **Out of Memory**: Reduce `tile_pad_size` or process smaller inputs. GPU VRAM is the usual bottleneck.
4. **Model Download Fails**: Check internet connection, disk space, and HuggingFace access.
5. **Slow Processing**: Confirm a hardware-accelerated provider is active. The runtime log prints which provider was selected on model load.

## Comparison with API-based Solutions

| Feature | Local HAT | Cloud Enhancement API |
|---------|-----------|----------------------|
| Privacy | Complete privacy | Images sent to provider |
| Cost | Hardware cost only | Per-image pricing |
| Latency | Hardware dependent | Network + processing latency |
| Availability | Offline capable | Internet required |
| Quality Control | Consistent results | Variable quality |
| Batch Processing | Unlimited | Rate limited |
| Customization | Model selection, parameters | Limited API options |
| Setup Complexity | Model download required | API key only |
| File Size Limits | Hardware limited | API restrictions |

## Advanced Usage

### Comparing HAT with Real-ESRGAN in a single workflow
```yaml
workflow:
  title: Side-by-side upscale
  jobs:
    - id: hat
      component: hat-upscaler
      input:
        image: ${input.image}
    - id: real-esrgan
      component: real-esrgan-upscaler
      input:
        image: ${input.image}
```

### Multi-Stage Enhancement Pipeline
```yaml
workflows:
  - id: photo-restoration
    jobs:
      - id: upscale
        component: hat-upscaler
        input:
          image: ${input.image}
      - id: denoise
        component: image-denoiser
        input:
          image: ${upscale.output}
```
