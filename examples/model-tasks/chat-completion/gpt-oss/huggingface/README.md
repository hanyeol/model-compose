# Chat Completion with gpt-oss-20b (HuggingFace)

This example runs OpenAI's **gpt-oss-20b**, an open-weight chat model from OpenAI's `gpt-oss` series, via the HuggingFace driver.

## Overview

1. **Local OpenAI Open-Weight Model**: Loads `openai/gpt-oss-20b` through HuggingFace transformers.
2. **Conversational Format**: System + user prompt, single-block reply.
3. **No External API**: Runs fully locally after download.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- A GPU with **~40GB+ VRAM** recommended for comfortable inference at bfloat16/float16; quantization can shrink this.
- Python environment is managed automatically.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/gpt-oss/huggingface
   ```

2. Ensure you have accepted any license terms on the HuggingFace model page and set `HF_TOKEN` if gated.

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

   **Using Web UI:** open http://localhost:8081.

   **Using CLI:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain quantum computing in simple terms."
   }'
   ```

## Component Details

### Chat Completion Model Component

- **Family**: OpenAI `gpt-oss` (OpenAI's open-weight chat model series).
- **Repo**: `openai/gpt-oss-20b`.
- **Approx. parameters**: ~20B dense parameters.
- **VRAM**: ~40GB in bfloat16; ~20-24GB with 4-bit quantization. A single H100 / A100 (80GB) handles it comfortably.
- **License**: OpenAI open-weight license (check the model card for commercial terms).
- **Notable features**: Instruction-tuned, aligned with OpenAI's chat formatting conventions (system / user / assistant roles).

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `system_prompt` | text | No | System message defining assistant behavior |
| `user_prompt` | text | Yes | User turn |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Complete assistant response |

## Troubleshooting

- **Out of memory**: Load in 4-bit (bitsandbytes) or use a smaller sibling model.
- **Slow responses**: Make sure CUDA PyTorch is installed and the GPU is actually used.
- **Long first-run download**: Weights are ~40GB raw.
