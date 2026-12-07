# Text Generation with SGLang (SmolLM3-3B) Example

This example demonstrates how to run the `text-generation` task with the built-in **SGLang** driver, loading SmolLM3-3B into a dedicated virtual environment and completing a raw prompt.

## Overview

The workflow performs non-streaming prompt-based text generation:

1. **SGLang Engine**: The model is loaded by SGLang inside an isolated `virtualenv` runtime so SGLang's dependencies stay separate from the main environment.
2. **Compact Base Model**: `HuggingFaceTB/SmolLM3-3B` (~6GB on disk) is a 3B-parameter causal LM used here without a chat template — pure prompt continuation.
3. **Prompt-Based Shape**: Takes a single `prompt` string and returns the generated continuation as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU is required for SGLang (Linux + NVIDIA); macOS/CPU-only setups will not run this example.
- At least ~8GB of free VRAM for SmolLM3-3B in fp16 plus KV cache at `context_length: 4096`.
- Python 3.10+ (used to build the virtual environment).

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/text-generation/smollm3/sglang
   ```

2. On first run, the component bootstraps `.venv/sglang`, installs SGLang, and downloads the SmolLM3 weights.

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

### Text Generation Model Component (SGLang)
- **Type**: `model` component with `task: text-generation` and `driver: sglang`
- **Model**: `HuggingFaceTB/SmolLM3-3B` (3B parameters, Apache-2.0 licensed causal LM)
- **Runtime**: `virtualenv` at `.venv/sglang`
- **Engine Options**:
  - `context_length: 4096` — context window cap kept small so the example boots on modest GPUs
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

### Larger Context Window

```yaml
component:
  options:
    context_length: 32768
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

- **CUDA errors / out of memory**: Lower `mem_fraction_static` (e.g. `0.7`) or `context_length`, or switch to a smaller model.
- **First run is slow**: SGLang installation and model download happen on first boot; subsequent runs reuse the cache.
- **SGLang install failures**: Check the SGLang release notes for the matching CUDA + PyTorch version pair.

## See Also

- `../huggingface/` — same model on the HuggingFace driver (no SGLang dependency)
- `../vllm/` — same model on the vLLM driver
