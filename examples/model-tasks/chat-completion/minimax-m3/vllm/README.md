# Chat Completion with MiniMax M3 (vLLM) Example

This example demonstrates how to run the `chat-completion` task with the built-in **vLLM** driver, loading the **MiniMax M3** model into a dedicated virtual environment and generating a chat response.

## Overview

The workflow performs non-streaming chat completion:

1. **vLLM Engine**: The model is loaded by vLLM inside an isolated `virtualenv` runtime, so vLLM's dependencies do not pollute the main model-compose environment.
2. **MiniMax M3**: `MiniMaxAI/MiniMax-M3` is a long-context mixture-of-experts chat model from MiniMax AI, tuned for reasoning and instruction following.
3. **Standard Chat Format**: Takes a `system` prompt and a `user` prompt and returns the full response as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU with ample VRAM is required. MiniMax M3 is a large MoE model; multi-GPU hosts are strongly recommended.
- vLLM primarily targets Linux + NVIDIA; macOS/CPU-only setups will not run this example.
- Python 3.10+ (used to build the virtual environment).

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/minimax-m3/vllm
   ```

2. On first run, the component bootstraps `.venv/vllm`, installs vLLM into it, and downloads the MiniMax M3 weights. No manual setup is required.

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
         "user_prompt": "Summarize the architecture of mixture-of-experts models."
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
     "user_prompt": "Summarize the architecture of mixture-of-experts models."
   }'
   ```

## Component Details

### Chat Completion Model Component (vLLM)
- **Type**: `model` component with `task: chat-completion` and `driver: vllm`
- **Model**: `MiniMaxAI/MiniMax-M3` — MoE chat model from MiniMax AI
- **Notable Features**: Long context window, strong reasoning on math and code benchmarks
- **License**: Refer to the model card on the Hugging Face Hub
- **Runtime**: `virtualenv` at `.venv/vllm` — vLLM is installed only there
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

- **CUDA out of memory**: Lower `gpu_memory_utilization` or `max_model_len`, or enable tensor parallelism across multiple GPUs.
- **First run is slow**: vLLM installation and the large MoE weight download happen on first boot; subsequent runs reuse the cache.
- **vLLM install failures**: Check that your CUDA toolkit matches vLLM's supported range on the vLLM release notes.
