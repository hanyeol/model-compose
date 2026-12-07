# PEGASUS Summarization Example

This example summarizes news-style articles into a single abstractive sentence with `google/pegasus-xsum`, running through model-compose's `text-to-text` task. PEGASUS is pretrained with a gap-sentences objective that aligns closely with abstractive summarization, and the XSum fine-tune pushes it toward very short, extreme summaries.

## Overview

- **Architecture**: `pegasus` (seq2seq transformer)
- **Model**: [`google/pegasus-xsum`](https://huggingface.co/google/pegasus-xsum) (~568M parameters)
- **License**: Apache-2.0
- **Strengths**: Produces a concise one-sentence summary; well matched to news-article inputs
- **Limits**: 512-token input (longer articles get truncated); not instruction-tuned, so it only summarizes — no translation or Q&A

## Preparation

- model-compose installed and on your PATH
- ~2 GB disk for the checkpoint, 8 GB+ RAM recommended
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
  -d '{"input": {"text": "<news article text here>"}}'
```

Or open the Gradio UI at http://localhost:8081 and paste the article.

## Workflow

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `text` | text | yes | Article or passage to summarize (up to 512 tokens) |

Output:

| Field | Type | Description |
|-------|------|-------------|
| `summary` | text | One-sentence abstractive summary |

## Tips

- PEGASUS-XSum is tuned for the extreme summarization style of the BBC XSum dataset — expect a single sentence. For longer multi-sentence summaries, switch to `google/pegasus-cnn_dailymail` or the BART example (`facebook/bart-large-cnn`).
- Input is capped at 512 tokens in this config. For longer documents, split into logical chunks first and either summarize each or run a hierarchical pass.
- `num_beams: 8` with `length_penalty: 0.8` is the recipe published by the PEGASUS authors for XSum; it favors short, high-quality outputs.
- The `architecture: pegasus` line activates the PEGASUS-specific tokenizer and decoding defaults — leave it set when swapping to another `google/pegasus-*` checkpoint.
