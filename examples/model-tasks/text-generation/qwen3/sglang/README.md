# Text Generation with SGLang (Qwen3-0.6B) Example

This example demonstrates how to run the `text-generation` task with the built-in **SGLang** driver, loading Qwen3-0.6B into a dedicated virtual environment and completing a raw prompt.

## Overview

The workflow performs non-streaming prompt-based text generation:

1. **SGLang Engine**: The model is loaded by SGLang inside an isolated `virtualenv` runtime so SGLang's dependencies stay separate from the main environment.
2. **Tiny Qwen3 Variant**: `Qwen/Qwen3-0.6B` (~1.2GB on disk) is the smallest Qwen3 checkpoint — ideal as a quick smoke test for the SGLang driver before scaling up.
3. **Prompt-Based Shape**: Takes a single `prompt` string and returns the generated continuation as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU is required for SGLang (Linux + NVIDIA); macOS/CPU-only setups will not run this example.
- At least ~3GB of free VRAM for Qwen3-0.6B in fp16 plus KV cache at `context_length: 2048`.
- Python 3.10+ (used to build the virtual environment).

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/text-generation/qwen3/sglang
   ```

2. On first run, the component bootstraps `.venv/sglang`, installs SGLang, and downloads the Qwen3 weights.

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

### Text Generation Model Component (SGLang)
- **Type**: `model` component with `task: text-generation` and `driver: sglang`
- **Model**: `Qwen/Qwen3-0.6B` (0.6B parameters, Apache-2.0 licensed causal LM)
- **Runtime**: `virtualenv` at `.venv/sglang`
- **Engine Options**:
  - `context_length: 2048` — context window cap; raise it when prompts and completions grow
  - `mem_fraction_static: 0.85` — fraction of GPU memory reserved for the model and KV cache

### Why SGLang
- **Structured Generation**: SGLang excels at structured outputs, constrained decoding, and multi-step generation programs — useful when you want to grow this prompt-completion example into a JSON or grammar-constrained pipeline.
- **RadixAttention**: Prefix caching across requests can be a win for workloads that share leading prompt text.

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

- **CUDA errors / out of memory**: Lower `mem_fraction_static` (e.g. `0.7`) or `context_length`, or stay on the 0.6B variant.
- **First run is slow**: SGLang installation and model download happen on first boot; subsequent runs reuse the cache.
- **SGLang install failures**: Check the SGLang release notes for the matching CUDA + PyTorch version pair.

## See Also

- `../huggingface/` — same model on the HuggingFace driver (no SGLang dependency)
- `../vllm/` — same model on the vLLM driver
