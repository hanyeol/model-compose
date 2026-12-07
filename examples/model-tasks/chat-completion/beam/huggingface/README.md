# Chat Completion with Reflection Beam-1.0 (HuggingFace)

This example runs Reflection's Beam-1.0-501B-A23B chat model through the built-in HuggingFace `chat-completion` task.

## Overview

The workflow performs non-streaming chat completion:

1. **Local Chat Model**: Runs the pretrained Beam-1.0 model locally using HuggingFace transformers.
2. **Conversational Format**: Supports `system` and `user` message roles for structured conversations.
3. **Automatic Model Management**: Downloads and caches the model on first use.
4. **Remote Code**: The repo ships a custom MoE modeling class, so `trust_remote_code: true` is set in `model-compose.yml`. Only enable this when you trust the repository publisher.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- Serious hardware. Beam-1.0 is a 501B-total-parameter mixture-of-experts model with ~23B active parameters per token. Multi-GPU (e.g. 8x H100 80GB) or heavy quantization is effectively required for full-precision inference.
- Python environment with `transformers` and `torch` (managed automatically).

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/beam/huggingface
   ```

2. No additional environment configuration required beyond having enough VRAM and disk (several hundred GB of model files) available.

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
         "user_prompt": "Outline a short essay on the limits of self-reflection in language models."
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
     "user_prompt": "Outline a short essay on the limits of self-reflection in language models."
   }'
   ```

## Component Details

### Chat Completion Model Component
- **Type**: `model` component with `task: chat-completion` (HuggingFace driver)
- **Model**: `reflection/Beam-1.0-501B-A23B`
- **Parameters**: 501B total, ~23B active per token (sparse mixture-of-experts)
- **VRAM**: Expect multi-hundred-GB of weights; practical inference requires multi-GPU sharding or aggressive quantization (int4/int8)
- **License**: Reflection community license (verify terms before commercial use)
- **Notable Features**: Large MoE with self-reflection-oriented training, strong reasoning and writing quality, long-context chat
- **Remote Code**: Requires `trust_remote_code: true` to load the repository's custom MoE classes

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

- **Remote-code errors**: Make sure `trust_remote_code: true` is present under `model:`. Without it, the MoE modeling files will not load.
- **Out of memory**: This checkpoint is enormous. Use a quantized release of the same weights, shard across GPUs, or move to a hosted inference endpoint.
- **Slow first run**: The first boot downloads several hundred GB of weights and custom modules; be patient and ensure the HuggingFace cache lives on fast storage.
