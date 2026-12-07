# Chat Completion with Xing 4.0 (HuggingFace)

This example runs XingChen's **Xing 4.0 29B-A4B** chat model locally with the built-in `chat-completion` task on the HuggingFace driver.

## Overview

1. **Local Xing Model**: Loads `XingChen-AGI/Xing4.0-29B-A4B` via HuggingFace transformers.
2. **Custom Architecture**: The repo ships its own modeling code, so the config enables `trust_remote_code: true`.
3. **Sparse MoE**: Xing 4.0 29B-A4B is a sparse mixture-of-experts model that activates ~4B parameters per token.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- A HuggingFace account; Xing 4.0 is openly downloadable but may require accepting the XingChen community terms on the model card.
- GPU recommended; the 29B total weights do not fit on a small GPU — budget for at least ~24GB VRAM at bfloat16 for single-GPU loading, or use quantization / tensor parallelism.

### About `trust_remote_code: true`

The Xing 4.0 repository defines its MoE architecture in Python files bundled with the weights rather than relying solely on built-in HuggingFace transformers architectures. Setting `trust_remote_code: true` lets the loader execute that code. Only enable this for repositories you trust.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/xing/huggingface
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

- **Family**: XingChen Xing 4.0 — fourth-generation release of the XingChen chat line.
- **Repo**: `XingChen-AGI/Xing4.0-29B-A4B` (instruction-tuned, sparse MoE).
- **Approx. parameters**: ~29B total, ~4B active per token.
- **VRAM**: ~24GB in bfloat16 on a single GPU when loading only one expert group at a time; multi-GPU recommended for full-rate throughput.
- **License**: XingChen community license (check the model card for commercial-use terms).
- **Notable features**: Sparse MoE with low active-parameter cost, strong Chinese/English coverage, long-context support, tool-use primitives.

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
- **Out of memory**: Enable 4-bit quantization, tensor parallelism, or switch to a smaller XingChen tier.
- **Slow first run**: Initial MoE weight download is large (~29B parameters on disk).
