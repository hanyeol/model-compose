# Chat Completion with DeepSeek V4.1 Flash (vLLM)

This example runs **DeepSeek V4.1 Flash**, a mixture-of-experts chat model, through vLLM in an isolated virtual environment.

## Overview

1. **vLLM Engine**: The model is loaded by vLLM inside `.venv/vllm`, so vLLM's heavy deps stay out of the main environment.
2. **MoE Chat Model**: `deepseek-ai/DeepSeek-V4.1-Flash` is the "Flash" tier of the V4.1 line — optimized for low-latency serving while retaining MoE quality.
3. **Non-streaming Chat**: Takes a system prompt and a user prompt, returns the full reply as one block.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- CUDA-capable GPUs; the Flash tier is the smallest V4.1 variant but is still an MoE model and benefits from multi-GPU inference. Plan for at least 1-2x H100-class GPUs for comfortable serving.
- Python 3.10+ for the virtualenv.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/deepseek-v4/vllm
   ```

2. On first run, the component bootstraps `.venv/vllm`, installs vLLM, and downloads the DeepSeek weights.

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

   **Using Web UI:** open http://localhost:8081, fill the prompts, click "Run Workflow".

   **Using CLI:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain quantum computing in simple terms."
   }'
   ```

## Component Details

### Chat Completion Model Component (vLLM)

- **Family**: DeepSeek V4.1 (successor to DeepSeek V3; sparse MoE architecture).
- **Repo**: `deepseek-ai/DeepSeek-V4.1-Flash`.
- **Approx. parameters**: Total parameters in the hundreds of billions with only a small subset of experts activated per token ("Flash" is the leanest serving tier).
- **VRAM**: Multi-GPU recommended; the FP8/BF16 weights do not fit on a single consumer card.
- **License**: DeepSeek license (permissive for research and most commercial use — check the model card).
- **Notable features**: MoE routing, strong reasoning and coding scores, long-context support.

### Engine Options

- `max_model_len: 2048` — context window cap.
- `gpu_memory_utilization: 0.9` — fraction of GPU memory vLLM may claim.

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

- **OOM at load**: Enable tensor parallel across more GPUs or lower `gpu_memory_utilization` / `max_model_len`.
- **Slow first run**: vLLM install plus large MoE download.
