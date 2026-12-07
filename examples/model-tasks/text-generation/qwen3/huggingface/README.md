# Text Generation Example (Qwen3-0.6B)

This example generates text locally using Alibaba's Qwen3-0.6B, a compact dense causal language model from the Qwen3 family suitable for on-device generation, prompt completion, and lightweight instruction following.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient resources to run a 0.6B parameter model (recommended: 4GB+ RAM, GPU optional)
- Internet connection for the initial model download (~1.2GB)

## How to Run

1. Start the service:
   ```bash
   model-compose up
   ```

2. Run the workflow:

   **Using API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "Once upon a time in a distant galaxy"}}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your prompt
   - Click "Run Workflow"

   **Using CLI:**
   ```bash
   model-compose run --input '{"prompt": "Once upon a time in a distant galaxy"}'
   ```

## Component Details

- **Model**: [Qwen/Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B)
- **Family**: Qwen3 (dense decoder-only transformer)
- **Parameters**: ~0.6B
- **Context Length**: Up to 32,768 tokens
- **Languages**: Strong multilingual coverage (English, Chinese, and more)
- **Use Cases**: Prompt completion, drafting, on-device assistants, lightweight instruction following
- **License**: Apache-2.0

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Completed text including the original prompt |

## Tips

- **Why 0.6B**: Qwen3-0.6B is the smallest Qwen3 dense variant and fits on modest hardware (CPU or a small GPU). For stronger reasoning, step up to `Qwen/Qwen3-1.7B`, `Qwen/Qwen3-4B`, or `Qwen/Qwen3-8B`.
- **Sampling vs greedy**: Set `params.do_sample: true` together with `temperature` / `top_p` for more creative output. The default is greedy decoding, which is reproducible and fast.
- **Context window**: Qwen3-0.6B accepts up to 32k tokens. Long prompts increase both memory and latency linearly — truncate when possible.
- **Alternatives**:
  - `Qwen/Qwen3-1.7B` — more capable, still runs on CPU
  - `Qwen/Qwen3-4B` — balanced quality / cost
  - `Qwen/Qwen3-8B` — best general-purpose dense Qwen3

## Troubleshooting

- **Repetitive output**: Enable sampling (`do_sample: true`) or add a mild `repetition_penalty` (e.g., 1.1).
- **Out of memory**: Reduce `max_output_length`, or switch to CPU; a 0.6B model should fit easily in 4GB of RAM.
- **Slow first request**: Initial weight download (~1.2GB) and model load take under a minute; subsequent runs reuse the cache.
