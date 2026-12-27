# text-to-text

Encoder-decoder (seq2seq) text transformation — summarization, translation, and prompted instruction following. All families below load through `task: text-to-text` with `driver: huggingface` and architecture selected per family (`t5`, `bart`, `marian`, `pegasus`, `mbart`, or `auto` for M2M100-style models). Inputs come in as `text: ${input.text}` and the model emits a single generated string.

### BART

Facebook's bidirectional-encoder / autoregressive-decoder seq2seq model; `bart-large-cnn` is fine-tuned on CNN/DailyMail for abstractive news summarization and remains a reliable long-form summarizer baseline.

- **Checkpoints**: `facebook/bart-large-cnn`
- **Format / Driver**: `safetensors` / `huggingface` (`bart`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 2GB` (~400M params at fp16)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-text
    driver: huggingface
    architecture: bart
    model: facebook/bart-large-cnn
    max_concurrent_count: 1
    action:
      text: ${input.text as text}
      max_input_length: 1024
      params:
        do_sample: false
  ```

### T5 / FLAN-T5

Google's instruction-tuned encoder-decoder — one checkpoint handles summarization, translation, QA, and arbitrary free-form instructions by phrasing the task in the prompt (`summarize: ...`, `translate English to German: ...`). FLAN-T5 is the go-to pick when you want a single small seq2seq that covers many tasks.

- **Checkpoints**: `google/flan-t5-base`, `google/flan-t5-large`, `google/flan-t5-xl`
- **Format / Driver**: `safetensors` / `huggingface` (`t5`)
- **Devices**: CPU (base) / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (base, 250M) / `cuda: 2GB` (large, 780M) / `cuda: 6GB` (xl, 3B)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-text
    driver: huggingface
    architecture: t5
    model: google/flan-t5-base
    max_concurrent_count: 1
    action:
      text: ${input.prompt as text}
      max_input_length: 512
      max_output_length: 256
      params:
        do_sample: false
        num_beams: 4
  ```

### PEGASUS

Google's gap-sentence-pretrained seq2seq designed specifically for abstractive summarization; `pegasus-xsum` produces extreme single-sentence summaries of news articles, `pegasus-cnn_dailymail` produces longer multi-sentence ones. Choose over BART when you want tighter, more abstractive output.

- **Checkpoints**: `google/pegasus-xsum`, `google/pegasus-cnn_dailymail`
- **Format / Driver**: `safetensors` / `huggingface` (`pegasus`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 2GB` (~570M params at fp16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-text
    driver: huggingface
    architecture: pegasus
    model: google/pegasus-xsum
    max_concurrent_count: 1
    action:
      text: ${input.text as text}
      max_input_length: 512
      max_output_length: 64
      params:
        do_sample: false
        num_beams: 8
        length_penalty: 0.8
  ```

### mBART

Facebook's many-to-many multilingual seq2seq covering 50 languages in a single checkpoint. The source language is set on the tokenizer and the target language is forced as the first generated token via `forced_bos_token` (`en_XX`, `ko_KR`, `fr_XX`, …). Pick this when you need any-to-any translation across the mBART-50 set without juggling per-pair models.

- **Checkpoints**: `facebook/mbart-large-50-many-to-many-mmt`, `facebook/mbart-large-cc25`
- **Format / Driver**: `safetensors` / `huggingface` (`mbart`)
- **Devices**: CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 3GB` (~611M params at fp16)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-text
    driver: huggingface
    architecture: mbart
    model: facebook/mbart-large-50-many-to-many-mmt
    max_concurrent_count: 1
    action:
      text: ${input.text as text}
      max_input_length: 1024
      params:
        do_sample: false
        num_beams: 4
        forced_bos_token: ${input.target_lang | "fr_XX"}
  ```

### Marian (Helsinki-NLP opus-mt)

Compact bilingual translation models from the Helsinki-NLP OPUS-MT project — one checkpoint per language pair (`opus-mt-en-fr`, `opus-mt-ko-en`, `opus-mt-zh-en`, …). Pick these when you need a cheap, CPU-friendly translator for a fixed direction.

- **Checkpoints**: `Helsinki-NLP/opus-mt-en-fr`, `Helsinki-NLP/opus-mt-ko-en`, `Helsinki-NLP/opus-mt-zh-en`, and other `Helsinki-NLP/opus-mt-*` pairs
- **Format / Driver**: `safetensors` / `huggingface` (`marian`)
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (~75M params at fp16)
- **License**: apache-2.0
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-text
    driver: huggingface
    architecture: marian
    model: Helsinki-NLP/opus-mt-en-fr
    max_concurrent_count: 1
    action:
      text: ${input.text as text}
      max_input_length: 512
      params:
        do_sample: false
        num_beams: 4
  ```

### M2M100 (small100)

A distilled, single-checkpoint many-to-many translator derived from Facebook's M2M100 covering 100+ languages. `alirezamsh/small100` is the compact ~330M variant — a good middle ground when you want many-to-many coverage without the full mBART-50 memory footprint.

- **Checkpoints**: `alirezamsh/small100`
- **Format / Driver**: `safetensors` / `huggingface`
- **Devices**: CPU / CUDA (RTX 4090 class)
- **Runtime**: `native`
- **Demands (estimated)**: `cuda: 1GB` (~330M params at fp16)
- **License**: mit
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: text-to-text
    driver: huggingface
    model: alirezamsh/small100
    max_concurrent_count: 1
    action:
      text: ${input.text as text}
      max_input_length: 1024
      params:
        do_sample: false
  ```
