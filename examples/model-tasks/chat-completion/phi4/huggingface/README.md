# Chat Completion with Microsoft Phi-4 Example

This example demonstrates how to run the `chat-completion` task on the HuggingFace driver with **Microsoft Phi-4**, a 15B-parameter small-but-strong reasoning model.

## Overview

The workflow performs non-streaming chat completion:

1. **HuggingFace Driver**: The default driver loads the model via `transformers`; no separate runtime is bootstrapped.
2. **Phi-4**: `microsoft/phi-4` is a ~14-15B dense model trained on heavily curated / synthetic data. It punches above its weight on math, code, and reasoning while remaining practical to run on a single GPU.
3. **Standard Chat Format**: Takes a `system` prompt and a `user` prompt and returns the full response as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU with ~28-32GB VRAM for full precision, or ~16GB in bfloat16. A single consumer-grade high-end GPU is usually sufficient.
- Disk space for ~28GB of weights.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/phi4/huggingface
   ```

2. On first run, `transformers` downloads the weights into the Hugging Face cache.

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
         "user_prompt": "Prove that the sum of the first n odd numbers is n squared."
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
     "user_prompt": "Prove that the sum of the first n odd numbers is n squared."
   }'
   ```

## Component Details

### Chat Completion Model Component (HuggingFace)
- **Type**: `model` component with `task: chat-completion`
- **Model**: `microsoft/phi-4`
- **Parameters**: ~14-15B dense parameters
- **License**: Refer to the Microsoft Phi-4 model card on the Hugging Face Hub
- **Notable Features**: Strong math/code/reasoning per parameter, trained heavily on curated and synthetic data, single-GPU-friendly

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

```yaml
component:
  options:
    torch_dtype: bfloat16
```

### Sampling Parameters

For reasoning-heavy tasks, a lower temperature is often better:

```yaml
action:
  params:
    temperature: 0.2
    top_p: 0.95
    do_sample: true
```

## Troubleshooting

- **CUDA out of memory**: Switch to bfloat16, or try a quantized checkpoint from the community.
- **Overly terse output**: Phi-4 is trained to be concise. Nudge with an explicit system prompt such as "Think step by step and show your work."
- **Slow first run**: ~28GB of weights are downloaded on first boot; subsequent runs reuse the cache.
