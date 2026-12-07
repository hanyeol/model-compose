# Text Generation with vLLM (Qwen3-0.6B) Example

This example demonstrates how to run the `text-generation` task with the built-in **vLLM** driver, loading Qwen3-0.6B into a dedicated virtual environment and completing a raw prompt.

## Overview

The workflow performs non-streaming prompt-based text generation:

1. **vLLM Engine**: The model is loaded by vLLM inside an isolated `virtualenv` runtime, so vLLM's dependency tree stays separate from the main model-compose environment.
2. **Tiny Qwen3 Variant**: `Qwen/Qwen3-0.6B` (~1.2GB on disk) is the smallest Qwen3 checkpoint — ideal as a quick smoke test for the vLLM driver before scaling up.
3. **Prompt-Based Shape**: Takes a single `prompt` string and returns the generated continuation as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU is strongly recommended. vLLM primarily targets Linux + NVIDIA; macOS/CPU-only setups will not run this example.
- At least ~3GB of free VRAM for Qwen3-0.6B in fp16 plus KV cache at `max_model_len: 2048`.
- Python 3.10+ (used to build the virtual environment).

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/text-generation/qwen3/vllm
   ```

2. On first run, the component bootstraps `.venv/vllm`, installs vLLM into it, and downloads the Qwen3 weights. No manual setup is required.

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
     -d '{"input": {"prompt": "The three laws of robotics are"}}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your prompt
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"prompt": "The three laws of robotics are"}'
   ```

## Component Details

### Text Generation Model Component (vLLM)
- **Type**: `model` component with `task: text-generation` and `driver: vllm`
- **Model**: `Qwen/Qwen3-0.6B` (0.6B parameters, Apache-2.0 licensed causal LM)
- **Runtime**: `virtualenv` at `.venv/vllm` — vLLM is installed only there
- **Engine Options**:
  - `max_model_len: 2048` — context window cap; raise it when prompts and completions grow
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

### Larger Qwen3 Variant

```yaml
component:
  model: Qwen/Qwen3-1.7B  # or Qwen/Qwen3-4B, etc.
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

- **CUDA errors / out of memory**: Lower `gpu_memory_utilization` (e.g. `0.7`) or `max_model_len`, or stay on the 0.6B variant.
- **First run is slow**: vLLM installation and model download happen on first boot; subsequent runs reuse the cache.
- **vLLM install failures**: Check that your CUDA toolkit matches vLLM's supported range on the vLLM release notes.

## See Also

- `../huggingface/` — same model on the HuggingFace driver (no vLLM dependency)
- `../sglang/` — same model on the SGLang driver
