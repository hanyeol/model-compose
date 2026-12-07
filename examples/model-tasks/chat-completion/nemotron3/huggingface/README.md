# Chat Completion with NVIDIA Nemotron 3 Super 120B (FP8, HuggingFace)

This example runs **NVIDIA's Nemotron 3 Super 120B-A12B**, an FP8-quantized large MoE chat model, via the HuggingFace driver.

> **Serious hardware needed.** Even at FP8, a 120B / 12B-active MoE needs substantial GPU memory — plan for at least 1-2x H100/H200 (80-141GB) class GPUs.

## Overview

1. **Local Nemotron 3 Super**: Loads `nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-FP8` with HuggingFace transformers.
2. **FP8 Quantization**: Pre-quantized FP8 checkpoint — lower VRAM than BF16 at near-equivalent quality on Hopper+ GPUs.
3. **Non-streaming Chat**: System + user prompt, single-block reply.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- **Hopper-class GPUs** (H100 / H200) recommended for native FP8 compute; Ada Lovelace (L40S / RTX 6000 Ada) also supports FP8.
- ~120GB+ aggregate GPU memory recommended. Multi-GPU setup likely required.
- Accept the NVIDIA model license on the HuggingFace page and set `HF_TOKEN` (the repo is typically gated).

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/nemotron3/huggingface
   ```

2. Export your token:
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

- **Family**: NVIDIA Nemotron 3 (Nemotron Super tier, third generation).
- **Repo**: `nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-FP8`.
- **Approx. parameters**: 120B total, ~12B active per token (MoE); FP8-quantized.
- **VRAM**: ~120GB+ aggregate; works best on Hopper or newer FP8-capable GPUs.
- **License**: NVIDIA Open Model License (gated; check model card for commercial terms).
- **Notable features**: FP8 native, strong reasoning + instruction-following, enterprise-oriented alignment.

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

- **401 / gated access**: Accept the NVIDIA license and set `HF_TOKEN`.
- **OOM**: Add GPUs, enable tensor-parallel, or try a smaller Nemotron tier.
- **FP8 not supported**: Your GPU may lack native FP8 — upgrade to Hopper+ or use a BF16 checkpoint.
