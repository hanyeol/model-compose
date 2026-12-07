# Text Generation with vLLM (SmolLM3-3B) Example

This example demonstrates how to run the `text-generation` task with the built-in **vLLM** driver, loading SmolLM3-3B into a dedicated virtual environment and completing a raw prompt.

## Overview

The workflow performs non-streaming prompt-based text generation:

1. **vLLM Engine**: The model is loaded by vLLM inside an isolated `virtualenv` runtime, so vLLM's dependency tree stays separate from the main model-compose environment.
2. **Compact Base Model**: `HuggingFaceTB/SmolLM3-3B` (~6GB on disk) is a 3B-parameter causal LM used here without a chat template — pure prompt continuation.
3. **Prompt-Based Shape**: Takes a single `prompt` string and returns the generated continuation as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU is strongly recommended. vLLM primarily targets Linux + NVIDIA; macOS/CPU-only setups will not run this example.
- At least ~8GB of free VRAM for SmolLM3-3B in fp16 plus KV cache at `max_model_len: 4096`.
- Python 3.10+ (used to build the virtual environment).

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/text-generation/smollm3/vllm
   ```

2. On first run, the component bootstraps `.venv/vllm`, installs vLLM into it, and downloads the SmolLM3 weights. No manual setup is required.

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
     -d '{"input": {"prompt": "Once upon a time in a distant galaxy"}}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your prompt
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"prompt": "Once upon a time in a distant galaxy"}'
   ```

## Component Details

### Text Generation Model Component (vLLM)
- **Type**: `model` component with `task: text-generation` and `driver: vllm`
- **Model**: `HuggingFaceTB/SmolLM3-3B` (3B parameters, Apache-2.0 licensed causal LM)
- **Runtime**: `virtualenv` at `.venv/vllm` — vLLM is installed only there
- **Engine Options**:
  - `max_model_len: 4096` — context window cap kept small so the example boots on modest GPUs
  - `gpu_memory_utilization: 0.9` — fraction of GPU memory the engine may claim

### Why vLLM
- **Throughput**: PagedAttention and continuous batching give higher tokens/sec than naive HuggingFace generate once concurrent requests pile up.
- **Deterministic Setup**: The isolated virtualenv keeps vLLM's heavy dependency tree out of the main environment.

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `prompt` | text | Yes | The initial text the model should continue |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | The generated continuation produced by the model |

## Customization

### Larger Context Window

```yaml
component:
  options:
    max_model_len: 32768
```

### Sampling Parameters

```yaml
action:
  params:
    temperature: 0.9
    top_p: 0.95
    do_sample: true
```

## Troubleshooting

- **CUDA errors / out of memory**: Lower `gpu_memory_utilization` (e.g. `0.7`) or `max_model_len`, or switch to a smaller model.
- **First run is slow**: vLLM installation and model download happen on first boot; subsequent runs reuse the cache.
- **vLLM install failures**: Check that your CUDA toolkit matches vLLM's supported range on the vLLM release notes.

## See Also

- `../huggingface/` — same model on the HuggingFace driver (no vLLM dependency)
- `../sglang/` — same model on the SGLang driver
