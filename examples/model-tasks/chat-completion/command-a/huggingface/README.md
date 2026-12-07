# Chat Completion with Cohere Command A Example

This example demonstrates how to run the `chat-completion` task on the HuggingFace driver with **Cohere Command A (03-2025)**, Cohere's open-weights enterprise assistant release.

> **License notice**: Command A is distributed under **CC-BY-NC-4.0** (non-commercial). You may evaluate and experiment with it, but production/commercial deployments are not permitted under this license.

## Overview

The workflow performs non-streaming chat completion:

1. **HuggingFace Driver**: The default driver loads the model via `transformers`; no separate runtime is bootstrapped.
2. **Command A**: `CohereLabs/c4ai-command-a-03-2025` is Cohere's assistant model tuned for enterprise RAG, agentic tool use, and multilingual tasks. Note the Hugging Face org was renamed from **CohereForAI** to **CohereLabs**.
3. **Standard Chat Format**: Takes a `system` prompt and a `user` prompt and returns the full response as one block.

## Preparation

### Prerequisites

- model-compose installed and available in your `PATH`.
- A CUDA-capable GPU with ample VRAM. Command A is a large dense model; multi-GPU hosts are recommended.
- Agreement to the **CC-BY-NC-4.0** license terms for your intended use.

### Environment

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/chat-completion/command-a/huggingface
   ```

2. On first run, `transformers` downloads the weights into the Hugging Face cache.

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
         "user_prompt": "Summarize the benefits of retrieval-augmented generation."
       }
     }'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter your system prompt and user prompt
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Summarize the benefits of retrieval-augmented generation."
   }'
   ```

## Component Details

### Chat Completion Model Component (HuggingFace)
- **Type**: `model` component with `task: chat-completion`
- **Model**: `CohereLabs/c4ai-command-a-03-2025`
- **License**: **CC-BY-NC-4.0 (non-commercial only)**
- **Notable Features**: Strong multilingual coverage, enterprise RAG and tool-use tuning, long context

### Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `system_prompt` | text | No | System message that sets the assistant's behavior |
| `user_prompt` | text | Yes | User turn the assistant should respond to |

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `generated` | text | Complete assistant response as a single string |

## Customization

### Lower-Precision Loading

```yaml
component:
  options:
    torch_dtype: bfloat16
```

### Sampling Parameters

```yaml
action:
  params:
    temperature: 0.3
    top_p: 0.9
    do_sample: true
```

## Troubleshooting

- **CUDA out of memory**: Lower precision (bfloat16/int8), shard across more GPUs, or pick a smaller Cohere release.
- **Repo not found**: Make sure you use the `CohereLabs/...` path — the older `CohereForAI/...` org name was retired.
- **Commercial-use blockers**: Command A's CC-BY-NC-4.0 license excludes commercial use. Pick a different model for revenue-generating products.
