# Chat Completion with Granite 4.2 (HuggingFace)

This example runs IBM's **Granite 4.2 8B** chat model locally with the built-in `chat-completion` task on the HuggingFace driver.

## Overview

1. **Local Granite Model**: Loads `ibm-granite/granite-4.2-8b` via HuggingFace transformers.
2. **Conversational Format**: Accepts a `system` prompt and a `user` prompt and returns the full assistant reply.
3. **No External API**: Everything runs on your machine after the first model download.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- A HuggingFace account; the Granite 4.2 model card may require accepting an IBM license. Export `HF_TOKEN` if the download requires authentication.
- GPU strongly recommended; at ~8B parameters Granite 4.2 typically needs ~16GB VRAM in bfloat16, or less with 4-bit quantization.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/granite4/huggingface
   ```

2. Optionally export a HuggingFace token:
   ```bash
   export HF_TOKEN=hf_xxx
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
         "user_prompt": "Explain quantum computing in simple terms."
       }
     }'
   ```

   **Using Web UI:**
   - Open http://localhost:8081, enter prompts, click "Run Workflow".

   **Using CLI:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain quantum computing in simple terms."
   }'
   ```

## Component Details

### Chat Completion Model Component

- **Family**: IBM Granite 4.2 — IBM's enterprise-focused open foundation model line.
- **Repo**: `ibm-granite/granite-4.2-8b` (instruction-tuned).
- **Approx. parameters**: ~8B.
- **VRAM**: ~16GB in bfloat16; ~6-8GB with 4-bit quantization.
- **License**: Apache 2.0 (verify on the model card).
- **Notable features**: Strong code and enterprise-document performance, trained on IBM-curated data, long-context support, tool-use primitives aligned with IBM's agent stack.

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `system_prompt` | text | No | System message defining assistant behavior |
| `user_prompt` | text | Yes | User turn the assistant should respond to |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Complete assistant response |

## Troubleshooting

- **401 / access denied on model download**: You have not accepted the Granite license, or `HF_TOKEN` is missing.
- **Out of memory**: Enable 4-bit quantization or switch to a smaller Granite tier.
- **Slow first run**: Initial weights download is ~16GB.
