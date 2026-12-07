# Chat Completion with Llama 4 Scout Example

This example demonstrates how to run the `chat-completion` task on the HuggingFace driver with **Meta Llama 4 Scout**, a 17B-active-parameter mixture-of-experts chat model.

## Overview

The workflow performs non-streaming chat completion:

1. **HuggingFace Driver**: The default driver loads the model via `transformers`; no separate runtime is bootstrapped.
2. **Llama 4 Scout 17B 16E**: `meta-llama/Llama-4-Scout-17B-16E-Instruct` uses 16 experts with ~17B active parameters per token, giving strong quality at a reasonable active-compute budget.
3. **Standard Chat Format**: Takes a `system` prompt and a `user` prompt and returns the full response as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU with significant VRAM (multi-GPU strongly recommended for the full-precision weights).
- A Hugging Face access token with Llama 4 license acceptance — this is a **gated** model. Set `HF_TOKEN` (or `HUGGING_FACE_HUB_TOKEN`) in your environment before starting.

### Environment

1. Accept the Llama 4 license on the Hugging Face model page: `meta-llama/Llama-4-Scout-17B-16E-Instruct`.

2. Export your token:
   ```bash
   export HF_TOKEN=hf_...
   ```

3. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/llama4/huggingface
   ```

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
         "user_prompt": "Explain how mixture-of-experts routing works."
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
     "user_prompt": "Explain how mixture-of-experts routing works."
   }'
   ```

## Component Details

### Chat Completion Model Component (HuggingFace)
- **Type**: `model` component with `task: chat-completion`
- **Model**: `meta-llama/Llama-4-Scout-17B-16E-Instruct`
- **Parameters**: 16 experts, ~17B active per token (total parameters substantially larger)
- **License**: Meta Llama 4 Community License — **gated**, requires acceptance on Hugging Face
- **Notable Features**: Long context, instruction-tuned, native multilingual coverage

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

### Lower-Precision Loading

To fit on fewer GPUs, load in lower precision:

```yaml
component:
  options:
    torch_dtype: bfloat16
```

### Sampling Parameters

```yaml
action:
  params:
    temperature: 0.7
    top_p: 0.95
    do_sample: true
```

## Troubleshooting

- **401 / gated repo error**: Make sure `HF_TOKEN` is exported and that the account has accepted the Llama 4 license.
- **CUDA out of memory**: Use a lower-precision dtype, shard across more GPUs, or run a smaller instruction-tuned model while developing.
- **Slow first run**: The weights are large; the initial download dominates first-boot time.
