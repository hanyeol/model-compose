# FLAN-T5 Text-to-Text Example

This example runs `google/flan-t5-base` through the `text-to-text` model task to answer arbitrary natural-language instructions. FLAN-T5 is an instruction-tuned T5 variant, so the same checkpoint covers summarization, translation, question answering, and other short-form text transformations — the task is selected by phrasing it inside the prompt.

## Overview

- **Architecture**: `t5` (encoder-decoder seq2seq)
- **Model**: [`google/flan-t5-base`](https://huggingface.co/google/flan-t5-base) (~250M parameters)
- **License**: Apache-2.0
- **Strengths**: General instruction following at a small footprint; works offline and runs on CPU
- **Limits**: 512-token input / 256-token output in this config; not a chat model (no system prompt or conversation history)

## Preparation

- model-compose installed and on your PATH
- ~1 GB disk for the checkpoint, 4 GB+ RAM
- First run downloads the model from the HuggingFace Hub

## How to Run

Start the controller:

```bash
model-compose up
```

Call the workflow:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{"input": {"prompt": "Translate English to German: The weather is nice today."}}'
```

Or open the Gradio UI at http://localhost:8081 and enter a prompt.

### Sample prompts

- `summarize: <paragraph>`
- `translate English to French: <sentence>`
- `answer the question: What is the capital of Australia?`
- `classify the sentiment of this review: <review text>`

## Workflow

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `prompt` | text | yes | Instruction + content that FLAN-T5 should respond to |

Output:

| Field | Type | Description |
|-------|------|-------------|
| `response` | text | Model's generated answer |

## Tips

- FLAN-T5 is deterministic in this example (`do_sample: false`, 4 beams). Set `do_sample: true` and tune `temperature` / `top_p` under `params:` for more varied outputs.
- For longer passages, raise `max_input_length` up to `512` (the T5 position-embedding limit for this checkpoint) or step up to `flan-t5-large` / `flan-t5-xl`.
- The architecture field is `t5` because FLAN-T5 shares the T5 implementation; leaving `architecture: auto` would work as well.
- For a translation-only pipeline, Marian or mBART (sibling examples) are faster and smaller.
