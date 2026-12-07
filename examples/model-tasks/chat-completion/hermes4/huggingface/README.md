# Chat Completion with Nous Hermes 4 Example

This example demonstrates how to run the `chat-completion` task on the HuggingFace driver with **Nous Hermes 4 405B**, a large flagship assistant model from Nous Research.

## Overview

The workflow performs non-streaming chat completion:

1. **HuggingFace Driver**: The default driver loads the model via `transformers`; no separate runtime is bootstrapped.
2. **Hermes 4 405B**: `NousResearch/Hermes-4-405B` is a 405B dense/instruction-tuned chat model known for strong steerability, system-prompt adherence, and reasoning behavior.
3. **Standard Chat Format**: Takes a `system` prompt and a `user` prompt and returns the full response as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- **Extreme VRAM**: Full-precision 405B weights require a cluster-class host — think dual H200s at minimum, or an equivalent multi-node setup. Single consumer GPUs cannot load this model.
- Significant disk space for the raw weights (hundreds of gigabytes).

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/hermes4/huggingface
   ```

2. On first run, `transformers` downloads the weights from the Hugging Face Hub. For a hosted deployment, pre-download into the cache to avoid long cold starts.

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
         "user_prompt": "Draft a short research plan on fusion energy."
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
     "user_prompt": "Draft a short research plan on fusion energy."
   }'
   ```

## Component Details

### Chat Completion Model Component (HuggingFace)
- **Type**: `model` component with `task: chat-completion`
- **Model**: `NousResearch/Hermes-4-405B`
- **Parameters**: ~405B dense parameters
- **License**: Refer to the Nous Research model card on the Hugging Face Hub
- **Notable Features**: Strong instruction following, steerable assistant behavior, reasoning-focused tuning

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

To improve the chance of fitting on a two-GPU host, load in bfloat16:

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

- **CUDA out of memory**: 405B models cannot run on a single consumer GPU. Use multi-GPU hosts (H200×2 or larger), quantized checkpoints when available, or try a smaller Hermes release first.
- **Slow first run**: The raw weight download is the dominant cost. Pre-stage the cache for production.
- **Disk pressure**: Ensure the model cache lives on a volume with hundreds of gigabytes of free space.
