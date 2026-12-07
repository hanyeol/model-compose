# mBART-50 Many-to-Many Translation Example

This example translates between any pair of 50 supported languages with a single checkpoint — `facebook/mbart-large-50-many-to-many-mmt` — running through model-compose's `text-to-text` task. Unlike Marian (one pair per checkpoint), mBART-50 selects the target language at inference time by forcing it as the first generated token.

## Overview

- **Architecture**: `mbart` (multilingual seq2seq transformer)
- **Model**: [`facebook/mbart-large-50-many-to-many-mmt`](https://huggingface.co/facebook/mbart-large-50-many-to-many-mmt) (~610M parameters)
- **Languages**: 50, in any direction (`en_XX`, `ko_KR`, `fr_XX`, `zh_CN`, `ja_XX`, `de_DE`, `es_XX`, `ru_RU`, `ar_AR`, ...)
- **License**: MIT
- **Strengths**: One model covers many directions — great when the target language varies per request

## Preparation

- model-compose installed and on your PATH
- ~2.5 GB disk for the checkpoint, 8 GB+ RAM recommended (GPU strongly recommended for throughput)
- First run downloads the model from the HuggingFace Hub

## How to Run

Start the controller:

```bash
model-compose up
```

Call the workflow (English -> French, then English -> Korean):

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{"input": {"text": "The weather is nice today.", "target_lang": "fr_XX"}}'

curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{"input": {"text": "The weather is nice today.", "target_lang": "ko_KR"}}'
```

Or open the Gradio UI at http://localhost:8081, enter text, and pick a target language code.

## Workflow

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `text` | text | yes | - | Text to translate |
| `target_lang` | text | no | `fr_XX` | mBART-50 language code for the target (e.g. `ko_KR`, `zh_CN`, `ja_XX`) |

Output:

| Field | Type | Description |
|-------|------|-------------|
| `translated` | text | Translated text in the requested target language |

## Tips

- mBART-50 uses `<lang>_<REGION>` codes, not ISO-639-1: `en_XX`, `fr_XX`, `de_DE`, `ko_KR`, `zh_CN`, `ja_XX`, etc. Check the model card for the full 50-language list.
- The source language is auto-detected by the tokenizer in this configuration, which works for most inputs; for tightly-controlled use cases you can override the tokenizer's `src_lang` in a custom setup.
- Translation quality is strong for high-resource pairs but noticeably weaker for low-resource languages — compare against a dedicated Marian pair model if needed.
- Drop `num_beams` to `1` for faster inference when latency matters more than fluency.
