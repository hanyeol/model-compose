# Marian Translation Example

This example translates English text into French with the Helsinki-NLP MarianMT checkpoint `Helsinki-NLP/opus-mt-en-fr`, running through model-compose's `text-to-text` task. Marian checkpoints are strict single-direction translators — one checkpoint per language pair — but each is tiny (~300 MB) and fast on CPU, which makes them a solid fit for offline translation pipelines.

## Overview

- **Architecture**: `marian` (Marian seq2seq transformer)
- **Model**: [`Helsinki-NLP/opus-mt-en-fr`](https://huggingface.co/Helsinki-NLP/opus-mt-en-fr)
- **Direction**: English -> French (fixed by the checkpoint)
- **License**: Apache-2.0 (checkpoints trained on OPUS data)
- **Strengths**: Small, fast, CPU-friendly; hundreds of language pairs available under the `Helsinki-NLP/opus-mt-*` namespace

## Preparation

- model-compose installed and on your PATH
- ~400 MB disk for the checkpoint, 2 GB+ RAM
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
  -d '{"input": {"text": "The weather is nice today."}}'
```

Or open the Gradio UI at http://localhost:8081 and submit English text.

## Workflow

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `text` | text | yes | English sentence or paragraph to translate |

Output:

| Field | Type | Description |
|-------|------|-------------|
| `translated` | text | French translation |

## Tips

- Marian is a strict pair-specific model; to translate another direction, swap `model:` to another `Helsinki-NLP/opus-mt-<src>-<tgt>` repository (for example `opus-mt-en-de`, `opus-mt-ko-en`, `opus-mt-fr-en`). The `architecture: marian` line stays the same.
- Marian handles paragraphs well up to ~512 tokens; for longer documents, split into sentences before calling the workflow and join the outputs.
- Beam search (`num_beams: 4`) gives better fluency than greedy decoding at a small latency cost; drop to `num_beams: 1` for maximum throughput.
- For a many-to-many single-checkpoint alternative (one model covers 50 languages in any direction), see the sibling mBART example.
