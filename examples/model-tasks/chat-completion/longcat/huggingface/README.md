# Chat Completion with LongCat 2.0 (HuggingFace)

This example runs Meituan's **LongCat 2.0** chat model locally with the built-in `chat-completion` task on the HuggingFace driver.

## Overview

1. **Local LongCat Model**: Loads `meituan-longcat/LongCat-2.0` via HuggingFace transformers.
2. **Custom Architecture**: The repo ships its own modeling code, so the config enables `trust_remote_code: true`.
3. **Conversational Format**: Accepts a `system` prompt and a `user` prompt and returns the full assistant reply.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- A HuggingFace account; LongCat 2.0 is openly downloadable but may require accepting the Meituan community terms on the model card.
- GPU recommended; VRAM needs depend on the exact LongCat 2.0 tier — budget for a multi-GPU setup if you pick a large variant, or ~16-24GB VRAM for mid-sized tiers in bfloat16.

### About `trust_remote_code: true`

The LongCat 2.0 repository defines its model architecture in Python files bundled with the weights rather than relying solely on built-in HuggingFace transformers architectures. Setting `trust_remote_code: true` lets the loader execute that code. Only enable this for repositories you trust.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/longcat/huggingface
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

- **Family**: Meituan LongCat 2.0 — the second-generation release of Meituan's LongCat chat line.
- **Repo**: `meituan-longcat/LongCat-2.0` (instruction-tuned).
- **Approx. parameters**: Large-scale model; exact size depends on the LongCat 2.0 variant (check the model card for the specific parameter count).
- **VRAM**: Multi-GPU recommended for the full-precision checkpoint; mid-sized tiers run in ~16-24GB VRAM at bfloat16.
- **License**: Meituan community license (check the model card for commercial-use terms).
- **Notable features**: Long-context support, strong Chinese/English bilingual performance, custom architecture optimized for cost-efficient serving.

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

- **`trust_remote_code` prompt or error**: The config already sets `trust_remote_code: true`; make sure you have not patched it off, and that your transformers version is recent enough to run the repo's custom code.
- **Out of memory**: Lower precision or try a smaller LongCat variant.
- **Slow first run**: Initial weights download is large.
