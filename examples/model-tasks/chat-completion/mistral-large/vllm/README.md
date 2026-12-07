# Chat Completion with Mistral Large 4 (vLLM)

This example runs **Mistral AI's Mistral-Large-4-1T-A52B**, a very large mixture-of-experts chat model, through vLLM.

> **Extraordinary hardware requirements.** Mistral Large 4 is roughly a **1T-parameter MoE with ~52B active per token**. Realistic serving needs an **8x H100/H200 server** or an equivalent multi-node setup.

## Overview

1. **vLLM Engine**: The model is loaded by vLLM inside `.venv/vllm`.
2. **Trust Remote Code**: This model ships custom modeling code, so `trust_remote_code: true` is enabled in the component.
3. **Non-streaming Chat**: Returns the full reply as one block.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- **GPU cluster**: 8x H100 80GB / H200 141GB class GPUs with NVLink recommended. Not runnable on a single consumer GPU.
- ~1TB+ free disk for weights.
- Python 3.10+ for the virtualenv.
- Accept the Mistral license on HuggingFace and export `HF_TOKEN` (repo is typically gated).

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/mistral-large/vllm
   ```

2. Export your token:
   ```bash
   export HF_TOKEN=hf_xxx
   ```

   On first run, the component bootstraps `.venv/vllm`, installs vLLM, and downloads the model.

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

- **Family**: Mistral Large 4 (fourth generation of Mistral's flagship line; MoE architecture).
- **Repo**: `mistralai/Mistral-Large-4-1T-A52B`.
- **Approx. parameters**: ~1T total, ~52B active per token (MoE).
- **VRAM**: Multi-GPU / multi-node; FP8 or equivalent quantization strongly recommended.
- **License**: Mistral AI license (gated; check model card for commercial terms).
- **Notable features**: Very long context, strong multilingual + reasoning performance, ships custom modeling code (`trust_remote_code: true`).

### Engine Options

- `max_model_len: 2048` — conservative default, raise with care.
- `gpu_memory_utilization: 0.9`.
- `trust_remote_code: true` — enabled on the model block because the architecture definition lives in the model repo.

### Input / Output

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `system_prompt` | text | No | System message |
| `user_prompt` | text | Yes | User turn |

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Complete assistant response |

## Troubleshooting

- **OOM at load**: Enable tensor + expert parallelism across more GPUs, or use a quantized variant.
- **Download extremely slow / stalls**: Use a resumable transfer and verify disk space.
- **`trust_remote_code` error**: Confirm the flag is present on the model block; it's required for this architecture.
