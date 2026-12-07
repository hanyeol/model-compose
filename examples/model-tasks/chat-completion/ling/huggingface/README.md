# Chat Completion with Ling-3.0-flash (HuggingFace)

This example runs inclusionAI's Ling-3.0-flash chat model through the built-in HuggingFace `chat-completion` task, no external APIs required.

## Overview

The workflow performs non-streaming chat completion:

1. **Local Chat Model**: Runs the pretrained Ling-3.0-flash model locally using HuggingFace transformers.
2. **Conversational Format**: Supports `system` and `user` message roles for structured conversations.
3. **Automatic Model Management**: Downloads and caches the model on first use.
4. **No External APIs**: Fully offline chat completion after the initial download.

## Preparation

### Prerequisites

- model-compose installed and available in your PATH.
- Sufficient system resources to run the Ling-3.0-flash weights (bf16/fp16 recommended on a GPU with ~16GB VRAM, or quantized on smaller hardware).
- Python environment with `transformers` and `torch` (managed automatically).

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/ling/huggingface
   ```

2. No additional environment configuration required — the model and dependencies are managed automatically on first run.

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
         "user_prompt": "Give me three tips for writing clearer email."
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
     "user_prompt": "Give me three tips for writing clearer email."
   }'
   ```

## Component Details

### Chat Completion Model Component
- **Type**: `model` component with `task: chat-completion` (HuggingFace driver)
- **Model**: `inclusionAI/Ling-3.0-flash`
- **Parameters**: ~7B dense (Flash tier of the Ling 3.0 lineup)
- **VRAM**: ~16GB for bf16/fp16; less with int8/int4 quantization
- **License**: inclusionAI community license (verify before commercial use)
- **Notable Features**: Instruction-tuned conversational model, multilingual coverage with strong Chinese support, latency-optimized Flash tier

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

- **Out of memory**: Use a smaller quantization, close other GPU workloads, or move to a bigger card.
- **Slow first run**: Initial model download and weight loading can take several minutes.
- **Poor quality on specialized prompts**: Try tightening your system prompt or lowering `temperature`.
