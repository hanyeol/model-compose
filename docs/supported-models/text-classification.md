# text-classification

Assign one or more labels to an input text. Two shapes: closed-label classifiers (fixed head with named classes) and zero-shot NLI classifiers (any label set supplied at call time, scored via entailment against a hypothesis template). Models load through `task: text-classification` via `AutoModelForSequenceClassification`.

### Zero-shot NLI

Zero-shot classifiers trained on NLI data (entailment / contradiction) — the input text is scored against each label phrased as a hypothesis, so the label set can change at call time. MoritzLaurer's DeBERTa-v3 and ModernBERT-zeroshot models are the current quality baselines; `bart-large-mnli` is the original Facebook/MNLI checkpoint. Pick this family when your label set is dynamic or unknown at build time.

- **Checkpoints**: `MoritzLaurer/deberta-v3-base-zeroshot-v2.0`, `MoritzLaurer/deberta-v3-large-zeroshot-v2.0`, `MoritzLaurer/ModernBERT-base-zeroshot-v2.0`, `facebook/bart-large-mnli`, `cross-encoder/nli-deberta-v3-base`, `fastino/gliguard-LLMGuardrails-300M`
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (184M–400M at fp16)
- **License**: mit · apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-classification
    driver: huggingface
    model: MoritzLaurer/deberta-v3-base-zeroshot-v2.0
    labels: [ positive, negative, neutral ]
    max_concurrent_count: 1
    action:
      text: ${input.text}
      return_probabilities: true
  ```

### Toxic Comment

A DistilBERT classifier fine-tuned on the Jigsaw Toxic Comment corpus; predicts whether an input comment is toxic. Pick when you need a lightweight, English-only content-moderation baseline.

- **Checkpoints**: `martin-ha/toxic-comment-model`
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (110M at fp16)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-classification
    driver: huggingface
    model: martin-ha/toxic-comment-model
    labels: [ non-toxic, toxic ]
    max_concurrent_count: 1
    action:
      text: ${input.text}
      return_probabilities: true
  ```
