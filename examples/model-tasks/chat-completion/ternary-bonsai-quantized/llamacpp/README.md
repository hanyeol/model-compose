# Chat Completion with Ternary Bonsai 2 (llama.cpp, GGUF)

This example runs Prism ML's **Ternary Bonsai 2 9B** ternary-quantized chat model locally with llama.cpp via model-compose's built-in `llamacpp` driver.

## Overview

1. **llama.cpp Backend**: Loads a GGUF-format quantized checkpoint directly from HuggingFace.
2. **Ternary Quantization**: Ternary Bonsai 2 was trained to work with ternary {-1, 0, +1} weights, enabling extreme compression.
3. **OpenAI-Compatible Chat Format**: Supports system/user message roles.
4. **No External APIs**: Completely offline chat inference.

## Important: Only Q2_0 Is Officially Supported

The `prism-ml/Ternary-Bonsai-2-9B-gguf` repository publishes multiple quant variants:

- **`Q2_0`** — standard 2-bit GGUF quant. **This is the only quant that stock `llama-cpp-python` can load**, and it is what this example uses.
- **`PQ2_0` / `PTQ1_0`** — Prism ML's proprietary ternary-packed quants. They require Prism's custom kernel fork of llama.cpp and will fail to load with the mainline `llama-cpp-python` package.

If you need the smaller `PQ2_0` or `PTQ1_0` files, you must build llama.cpp from Prism's fork and install a matching `llama-cpp-python` build — that path is out of scope for this example.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- `llama-cpp-python` installed (see below).
- HuggingFace access to `prism-ml/Ternary-Bonsai-2-9B-gguf`.

### Install llama-cpp-python

```bash
# CPU only
pip install llama-cpp-python

# macOS with Metal (Apple Silicon)
CMAKE_ARGS="-DLLAMA_METAL=on" pip install llama-cpp-python

# CUDA (NVIDIA GPU)
CMAKE_ARGS="-DLLAMA_CUDA=on" pip install llama-cpp-python
```

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/ternary-bonsai-quantized/llamacpp
   ```

2. The driver downloads `ternary-bonsai-2-9b-Q2_0.gguf` from HuggingFace on first run. Export `HF_TOKEN` if the repo requires authentication.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "You are a helpful AI assistant.",
         "user_prompt": "Explain what ternary quantization means."
       }
     }'
   ```

   **Using Web UI:** open http://localhost:8081, fill the prompts, click "Run Workflow".

   **Using CLI:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain what ternary quantization means."
   }'
   ```

## Component Details

### Chat Completion Model Component (llama.cpp)

- **Family**: Prism ML Ternary Bonsai 2 — second-generation ternary-trained chat model line.
- **Repo**: `prism-ml/Ternary-Bonsai-2-9B-gguf`.
- **File used**: `ternary-bonsai-2-9b-Q2_0.gguf` (standard GGUF, stock-llama.cpp-compatible).
- **Approx. parameters**: ~9B total.
- **VRAM / RAM**: Q2_0 file is small (~2-3GB on disk), runs on ~4GB RAM for CPU inference or a modest GPU with Metal/CUDA offload.
- **License**: Prism ML open license (check the model card).
- **Notable features**: Ternary {-1, 0, +1} weight training enables aggressive quantization with limited quality loss, and the custom PQ2_0 / PTQ1_0 quants (requires Prism fork) push the footprint even lower.

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `system_prompt` | text | No | System message defining assistant behavior |
| `user_prompt` | text | Yes | User turn the assistant should respond to |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Complete assistant response |

## Troubleshooting

- **`unknown model architecture` / silent crash on load**: You likely picked a `PQ2_0` or `PTQ1_0` file; switch back to the `Q2_0` variant or install Prism's custom llama.cpp fork.
- **401 / access denied on model download**: Export `HF_TOKEN`.
- **Poor response quality**: Ternary quantization trades accuracy for footprint. If responses look degraded, try a higher-bit quant from a different repo.
- **Slow inference**: Enable GPU offloading with `n_gpu_layers: -1`.
