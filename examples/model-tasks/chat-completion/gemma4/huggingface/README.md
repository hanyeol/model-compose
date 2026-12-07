# Chat Completion with Gemma 4 (HuggingFace)

This example runs Google's **Gemma 4 E2B Instruct** model locally with the built-in `chat-completion` task on the HuggingFace driver.

## Overview

1. **Local Gemma 4 Model**: Loads `google/gemma-4-E2B-it` via HuggingFace transformers.
2. **Conversational Format**: Accepts a `system` prompt and a `user` prompt and returns the full assistant reply.
3. **No External API**: Everything runs on your machine after the first model download.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- A HuggingFace account with access accepted on the Gemma 4 model card (the repo is **gated**). Export `HF_TOKEN` before starting the controller.
- GPU strongly recommended; the E2B (effective 2B active) tier typically needs ~6-8GB VRAM in bfloat16.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/gemma4/huggingface
   ```

2. Accept the Gemma 4 license on HuggingFace, then:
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

- **Family**: Google Gemma 4 (fourth generation of the Gemma open model line).
- **Repo**: `google/gemma-4-E2B-it` (instruction-tuned).
- **Approx. parameters**: ~2B effective active parameters per token (E2B tier).
- **VRAM**: ~6-8GB in bfloat16; fits on a single consumer GPU.
- **License**: Gemma Terms of Use (gated access, requires acceptance on HuggingFace).
- **Notable features**: Strong multilingual coverage, long context, tool-use primitives, aligned with the Gemma safety policy.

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

- **401 / access denied on model download**: You have not accepted the Gemma license, or `HF_TOKEN` is missing.
- **Out of memory**: Lower precision or switch to a smaller Gemma 4 tier.
- **Slow first run**: Initial weights download is several GB.
