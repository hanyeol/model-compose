# Zero-Shot Text Classification Example (DeBERTa-v3)

This example classifies text into caller-supplied labels using MoritzLaurer's DeBERTa-v3-base zero-shot v2.0 checkpoint. The model is trained on natural-language-inference (NLI) data, so a single checkpoint can be aimed at any label set without additional fine-tuning.

## Prerequisites

- model-compose installed and available in your PATH
- Sufficient system resources for running DeBERTa-v3 base (recommended: 4GB+ RAM)
- Internet connection for the initial model download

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
     -d '{"input": {"text": "The food was cold and the service was rude."}}'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Enter the text you want to classify
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{"text": "The food was cold and the service was rude."}'
   ```

## Component Details

- **Model**: [MoritzLaurer/deberta-v3-base-zeroshot-v2.0](https://huggingface.co/MoritzLaurer/deberta-v3-base-zeroshot-v2.0)
- **Base architecture**: DeBERTa-v3 base (~184M parameters)
- **Approach**: NLI-based zero-shot — each label is scored as a hypothesis against the input premise
- **Labels**: Configured in `model-compose.yml` under `labels` — change this list to retarget the classifier
- **License**: MIT (model), Apache-2.0 (training data mix)

### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `predicted` | object | `{ "label": "...", "score": 0.0-1.0, "scores": [...] }` with one entry per label |

## Customizing Labels

Swap `labels` in `model-compose.yml` to retarget the classifier without changing weights:

```yaml
component:
  labels: [ billing, shipping, returns, technical-support, other ]
```

The zero-shot formulation handles arbitrary English label names; keep them short and semantically distinct for best results.

## Tips

- **Hypothesis template**: The v2.0 checkpoint internally uses `"This example is {label}."` — phrase labels so that template reads naturally.
- **Multi-label scenarios**: With `return_probabilities: true`, apply your own threshold (e.g. 0.5) on each score to detect multiple applicable labels per input.
- **Language**: The base model is English-first. For multilingual zero-shot, switch to `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`.

## Troubleshooting

- **Scores look uniform**: Labels may be semantically too close, or too abstract to match the input. Try more concrete, user-facing labels.
- **Out of memory**: Drop to a smaller NLI backbone such as `MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33`.
- **Slow first request**: Initial model download (~750 MB) and load can take a minute; subsequent runs reuse the cache.
