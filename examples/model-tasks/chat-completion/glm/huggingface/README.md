# Chat Completion with GLM-4.5 Air (HuggingFace)

This example runs **Z.ai's GLM-4.5-Air**, a compact variant of the GLM-4.5 chat model family, via the HuggingFace driver.

## Overview

1. **Local GLM-4.5 Model**: Loads `zai-org/GLM-4.5-Air` with HuggingFace transformers.
2. **Conversational Format**: System + user prompt, non-streaming reply.
3. **No External API**: Runs locally after model download.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- A GPU with roughly **~20-24GB+ VRAM** recommended for GLM-4.5-Air at bfloat16; quantization reduces this further.
- Python environment is managed automatically.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/glm/huggingface
   ```

2. Some GLM releases are gated; if so, accept the license on the model page and set `HF_TOKEN`.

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

- **Family**: Z.ai (formerly Zhipu AI) GLM-4.5 series.
- **Repo**: `zai-org/GLM-4.5-Air`.
- **Approx. parameters**: The "Air" tier is the compact member of the GLM-4.5 family — on the order of a dozen billion parameters.
- **VRAM**: ~20-24GB at bfloat16; fits on a single high-end consumer or professional GPU.
- **License**: GLM license (check the model card for commercial terms).
- **Notable features**: Strong Chinese + English performance, long-context support, tool-use.

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `system_prompt` | text | No | System message |
| `user_prompt` | text | Yes | User turn |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Complete assistant response |

## Troubleshooting

- **401 / gated**: Accept the license on HuggingFace and set `HF_TOKEN`.
- **Out of memory**: Use 4-bit quantization or offload with accelerate.
- **Slow first run**: Initial weights download is several GB.
