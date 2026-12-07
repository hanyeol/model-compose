# Chat Completion with Flint (HuggingFace)

This example runs Recursive's Flint chat model through the built-in HuggingFace `chat-completion` task.

## Overview

The workflow performs non-streaming chat completion:

1. **Local Chat Model**: Runs the pretrained Flint model locally using HuggingFace transformers.
2. **Conversational Format**: Supports `system` and `user` message roles for structured conversations.
3. **Automatic Model Management**: Downloads and caches the model on first use.
4. **Remote Code**: The repo ships custom modeling code, so `trust_remote_code: true` is set in `model-compose.yml`. Only enable this when you trust the repository publisher.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- Sufficient system resources to run the Flint weights. Plan for a GPU with ~16GB VRAM for bf16/fp16, or run quantized on smaller hardware.
- Python environment with `transformers` and `torch` (managed automatically).

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/flint/huggingface
   ```

2. No additional environment configuration required — the model and its custom modeling code are downloaded automatically on first run.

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
         "user_prompt": "Explain what a binary search tree is in one short paragraph."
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
     "user_prompt": "Explain what a binary search tree is in one short paragraph."
   }'
   ```

## Component Details

### Chat Completion Model Component
- **Type**: `model` component with `task: chat-completion` (HuggingFace driver)
- **Model**: `RecursiveSI/flint`
- **Parameters**: ~7B dense (mid-tier release of the Flint line)
- **VRAM**: ~16GB for bf16/fp16; lower with int8/int4 quantization
- **License**: Recursive community license (verify terms before commercial use)
- **Notable Features**: Instruction-tuned assistant model with research-focused training mix, custom modeling classes shipped in the repo
- **Remote Code**: Requires `trust_remote_code: true` to load the repository's custom classes

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `system_prompt` | text | No | System message defining the assistant's role and behavior |
| `user_prompt` | text | Yes | User message that the assistant should respond to |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | The assistant's response to the user message |

## Customization

### Sampling Parameters

```yaml
component:
  action:
    messages:
      - role: system
        content: ${input.system_prompt}
      - role: user
        content: ${input.user_prompt}
    params:
      max_length: 2048
      temperature: 0.7
      do_sample: true
```

## Troubleshooting

- **Remote-code errors**: Make sure `trust_remote_code: true` is present under `model:`. Without it, the custom modeling files will not load.
- **Out of memory**: Use a quantized checkpoint, lower `max_length`, or move to a larger GPU.
- **Slow first run**: The first boot downloads weights and the repo's Python modules; subsequent runs reuse the cache.
