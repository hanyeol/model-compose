# Chat Completion with Kimi K2.6 (vLLM)

This example runs **Moonshot AI's Kimi K2.6**, a frontier-scale mixture-of-experts chat model, through vLLM.

> **Warning: Extraordinary hardware requirements.** Kimi K2.6 is roughly a 1T-parameter MoE. Serving it at native precision typically requires **8x H200 (or equivalent) GPUs** with NVLink and fast interconnect. This is not a laptop or workstation example.

## Overview

1. **vLLM Engine**: Loads the model via vLLM inside an isolated `.venv/vllm` runtime.
2. **Frontier MoE**: `moonshotai/Kimi-K2.6` is Moonshot's flagship open-weight chat model.
3. **Non-streaming Chat**: Returns the full response as one block.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- **GPU cluster**: 8x H200 (141GB) class GPUs with NVLink / NVSwitch strongly recommended. H100 80GB x 8 may work with aggressive quantization but is not the native target.
- Hundreds of gigabytes of free disk for the weights (plan for ~1TB with safety margin).
- Fast network for the initial download.
- Python 3.10+.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/kimi-k2/vllm
   ```

2. On first run, the component bootstraps `.venv/vllm`, installs vLLM, and begins the (very large) weight download. You will likely want to configure tensor parallelism and expert parallelism beyond the defaults shown here before serving in earnest.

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

### Chat Completion Model Component (vLLM)

- **Family**: Moonshot AI Kimi K2 series.
- **Repo**: `moonshotai/Kimi-K2.6`.
- **Approx. parameters**: ~1T total parameters (MoE); only a fraction active per token.
- **VRAM**: Multi-node or 8x H200 class server; not runnable on a single GPU.
- **License**: Kimi K2 community license (check the model card for commercial terms).
- **Notable features**: Very long context, strong agentic / tool-use scores, multilingual.

### Engine Options

- `max_model_len: 2048` — kept conservative; raise with care, context memory scales quickly at this model size.
- `gpu_memory_utilization: 0.9`.

### Input / Output

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `system_prompt` | text | No | System message |
| `user_prompt` | text | Yes | User turn |

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Complete assistant response |

## Troubleshooting

- **OOM / fails to load**: You almost certainly need more GPUs, lower `max_model_len`, or an FP8-quantized checkpoint.
- **Download stalls**: Use a resumable transfer and check free disk space.
