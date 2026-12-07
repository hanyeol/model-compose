# Chat Completion with LFM2.5 (HuggingFace)

This example runs Liquid AI's **LFM2.5-2.6B** chat model locally with the built-in `chat-completion` task on the HuggingFace driver.

## Overview

1. **Local LFM2.5 Model**: Loads `LiquidAI/LFM2.5-2.6B` via HuggingFace transformers.
2. **Conversational Format**: Accepts a `system` prompt and a `user` prompt and returns the full assistant reply.
3. **No External API**: Everything runs on your machine after the first model download.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- A HuggingFace account; the LFM2.5 model card may require an access-request click on HuggingFace. Export `HF_TOKEN` if you have one configured.
- GPU strongly recommended; at ~2.6B parameters LFM2.5 typically needs ~6-8GB VRAM in bfloat16 and can also run slowly on CPU with enough RAM.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/lfm2/huggingface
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

- **Family**: Liquid AI LFM2.5 — second major generation of the Liquid Foundation Model line.
- **Repo**: `LiquidAI/LFM2.5-2.6B` (instruction-tuned).
- **Approx. parameters**: ~2.6B.
- **VRAM**: ~6-8GB in bfloat16; fits on a single consumer GPU, and can run on CPU with ~8GB+ RAM at reduced speed.
- **License**: Liquid AI open license (see the model card).
- **Notable features**: Hybrid Liquid-architecture backbone, efficient on edge and single-GPU hardware, long context, strong instruction following for its size.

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

- **401 / access denied on model download**: You have not completed the HuggingFace access flow, or `HF_TOKEN` is missing.
- **Out of memory**: Lower precision or try smaller sibling models from the LFM family.
- **Slow first run**: Initial weights download is a few GB.
