# Chat Completion with Muse Spark Open (vLLM)

This example runs **Meta Muse Spark Open**, a large mixture-of-experts chat model, through vLLM in an isolated virtual environment.

## Overview

1. **vLLM Engine**: The model is loaded by vLLM inside `.venv/vllm`, keeping vLLM's heavy dependencies out of the main environment.
2. **MoE Chat Model**: `meta-models/Muse-Spark-Open-816B-A42B` is Meta's "Muse" family open-weights release — an 816B total-parameter MoE that activates ~42B parameters per token.
3. **Non-streaming Chat**: Takes a system prompt and a user prompt and returns the full reply as one block.

## Preparation

### Prerequisites

- model-compose installed and available in `PATH`.
- A sizeable multi-GPU CUDA cluster. With 816B total / 42B active parameters, Muse Spark Open does not fit on a single node in BF16; plan for a tensor-parallel setup across multiple H100-class or MI300-class GPUs.
- Python 3.10+ for the virtualenv.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/muse-spark/vllm
   ```

2. On first run, the component bootstraps `.venv/vllm`, installs vLLM, and downloads the Muse Spark weights. The initial download is very large; make sure you have enough disk and bandwidth.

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

- **Family**: Meta Muse Spark (open-weights release of the Muse family).
- **Repo**: `meta-models/Muse-Spark-Open-816B-A42B`.
- **Approx. parameters**: 816B total, ~42B active per token (sparse MoE).
- **VRAM**: Multi-node / multi-GPU only; does not fit on a single consumer or workstation GPU.
- **License**: Meta Muse community license (check the model card for commercial-use terms).
- **Notable features**: Large expert pool with low active-parameter cost, strong reasoning and multilingual coverage, long-context support.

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

- **OOM at load**: Increase tensor-parallel degree across more GPUs, or lower `gpu_memory_utilization` / `max_model_len`.
- **Slow first run**: vLLM install plus very large MoE weight download.
- **Expert routing warnings**: vLLM version must support the Muse MoE architecture; upgrade vLLM if the model refuses to load.
