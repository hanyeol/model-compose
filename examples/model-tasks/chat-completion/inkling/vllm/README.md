# Chat Completion with Inkling-Small (vLLM)

This example runs Thinking Machines' Inkling-Small chat model through the built-in `vllm` driver, serving responses from an isolated virtual environment.

## Overview

The workflow performs non-streaming chat completion:

1. **vLLM Engine**: The model is loaded by vLLM inside an isolated `virtualenv` runtime so its dependency tree stays out of the main model-compose environment.
2. **Compact Instruction Model**: `thinkingmachines/Inkling-Small` is the small-tier entry in Thinking Machines' Inkling family, tuned for helpful conversational responses.
3. **Standard Chat Format**: Takes a `system` prompt and a `user` prompt and returns the full response as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU is strongly recommended. vLLM primarily targets Linux + NVIDIA; macOS/CPU-only setups will not run this example.
- Python 3.10+ (used to build the virtual environment).

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/inkling/vllm
   ```

2. On first run, the component bootstraps `.venv/vllm`, installs vLLM into it, and downloads the Inkling weights. No manual setup is required.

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
         "user_prompt": "Summarize the plot of Macbeth in two sentences."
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
     "user_prompt": "Summarize the plot of Macbeth in two sentences."
   }'
   ```

## Component Details

### Chat Completion Model Component (vLLM)
- **Type**: `model` component with `task: chat-completion` and `driver: vllm`
- **Model**: `thinkingmachines/Inkling-Small`
- **Parameters**: ~3B dense (Small tier of the Inkling family)
- **VRAM**: ~8GB for bf16/fp16 inference
- **License**: Thinking Machines community license (verify terms before commercial use)
- **Notable Features**: Instruction-following, concise helpful responses, low-latency inference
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
