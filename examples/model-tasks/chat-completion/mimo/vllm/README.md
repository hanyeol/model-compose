# Chat Completion with MiMo V2.6 Flash RL (vLLM)

This example runs Xiaomi's MiMo V2.6 Flash RL chat model through the built-in `vllm` driver, serving responses from an isolated virtual environment.

## Overview

The workflow performs non-streaming chat completion:

1. **vLLM Engine**: The model is loaded by vLLM inside an isolated `virtualenv` runtime so vLLM's heavy dependency tree does not leak into the main model-compose environment.
2. **RL-Tuned Flash Model**: `XiaomiMiMo/MiMo-V2.6-Flash-RL` is a reasoning-oriented chat model refined with reinforcement learning on top of Xiaomi's MiMo base.
3. **Standard Chat Format**: Takes a `system` prompt and a `user` prompt and returns the full response as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU is strongly recommended. vLLM primarily targets Linux + NVIDIA; macOS/CPU-only setups will not run this example.
- Python 3.10+ (used to build the virtual environment).

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/mimo/vllm
   ```

2. On first run, the component bootstraps `.venv/vllm`, installs vLLM into it, and downloads the MiMo weights. No manual setup is required.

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
         "user_prompt": "Explain reinforcement learning in simple terms."
       }
     }'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your system prompt and user prompt
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain reinforcement learning in simple terms."
   }'
   ```

## Component Details

### Chat Completion Model Component (vLLM)
- **Type**: `model` component with `task: chat-completion` and `driver: vllm`
- **Model**: `XiaomiMiMo/MiMo-V2.6-Flash-RL`
- **Parameters**: ~7B dense (Flash tier)
- **VRAM**: ~16GB for bf16/fp16; smaller with quantization
- **License**: MiMo community license (verify before commercial use)
- **Notable Features**: RL-refined reasoning, long-context chat, strong math and coding scores
- **Runtime**: `virtualenv` at `.venv/vllm`
- **Engine Options**:
  - `max_model_len: 2048` — context window cap
  - `gpu_memory_utilization: 0.9` — fraction of GPU memory the engine may claim

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `system_prompt` | text | No | System message that sets the assistant's behavior |
| `user_prompt` | text | Yes | User turn the assistant should respond to |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Complete assistant response as a single string |

## Customization

### Larger Context Window

```yaml
component:
  options:
    max_model_len: 8192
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

- **CUDA out of memory**: Lower `gpu_memory_utilization` (e.g. `0.7`) or `max_model_len`.
- **First run is slow**: vLLM installation and weight download happen on first boot; subsequent runs reuse the cache.
- **vLLM install failures**: Check that your CUDA toolkit matches vLLM's supported range.
