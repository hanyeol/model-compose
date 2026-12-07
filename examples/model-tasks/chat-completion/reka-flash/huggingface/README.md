# Chat Completion with Reka Flash 3 Example

This example demonstrates how to run the `chat-completion` task on the HuggingFace driver with **Reka Flash 3**, a 21B general-purpose chat model from Reka AI.

## Overview

The workflow performs non-streaming chat completion:

1. **HuggingFace Driver**: The default driver loads the model via `transformers`; no separate runtime is bootstrapped.
2. **Reka Flash 3**: `RekaAI/reka-flash-3` is a ~21B parameter instruction-tuned model positioned as a fast, general assistant with solid multilingual coverage.
3. **Standard Chat Format**: Takes a `system` prompt and a `user` prompt and returns the full response as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU with ~48GB of VRAM for full precision (one 48GB card or two 24GB cards). Lower precision reduces this.
- Sufficient disk space for ~40GB of weights.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/reka-flash/huggingface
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
         "user_prompt": "Give me three ideas for a weekend hiking trip."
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
     "user_prompt": "Give me three ideas for a weekend hiking trip."
   }'
   ```

## Component Details

### Chat Completion Model Component (HuggingFace)
- **Type**: `model` component with `task: chat-completion`
- **Model**: `RekaAI/reka-flash-3`
- **Parameters**: ~21B dense parameters
- **License**: Refer to the Reka AI model card on the Hugging Face Hub
- **Notable Features**: Fast general-purpose assistant, multilingual coverage, well-suited to mid-range GPU setups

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

```yaml
action:
  params:
    temperature: 0.7
    top_p: 0.95
    do_sample: true
```

## Troubleshooting

- **CUDA out of memory**: Switch to bfloat16, use a quantized variant if available, or shard across two GPUs.
- **Slow first run**: ~40GB of weights are downloaded on first boot; subsequent runs reuse the cache.
- **Tokenizer or chat-template errors**: Keep `transformers` up to date; Reka Flash 3 uses a model-specific chat template.
