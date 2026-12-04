# Response Format — Constrained Generation

`response_format` constrains a chat-completion or text-generation model so its output conforms to a given shape. All four model drivers (`huggingface`, `vllm`, `llamacpp`, `sglang`) support it; the underlying engine's grammar/structured-output machinery enforces the constraint.

## Types

```yaml
action:
  response_format:
    type: text | json_object | json_schema | grammar
    # ...variant fields
```

| `type` | Required fields | Meaning |
|--------|-----------------|---------|
| `text` | — | No constraint. Default when `response_format` is omitted. |
| `json_object` | — | Any valid JSON value. |
| `json_schema` | `schema` | Output must conform to the given JSON Schema. |
| `grammar` | `grammar` | Output must conform to a backend-native grammar string. |

### `json_schema`

```yaml
response_format:
  type: json_schema
  schema:
    type: object
    properties:
      answer: { type: string }
      confidence: { type: number }
    required: [answer]
```

### `grammar`

```yaml
response_format:
  type: grammar
  grammar: |
    root ::= "yes" | "no"
```

The `grammar` string is **backend-native and not portable across drivers**. See [Portability](#portability).

## Portability

| Type | Portable across drivers? | Notes |
|------|--------------------------|-------|
| `text` | ✓ | No-op everywhere. |
| `json_object` | ✓ | All four engines accept it. |
| `json_schema` | ✓ | Standard JSON Schema; identical semantics across drivers. |
| `grammar` | ✗ | Dialect depends on the driver — see table below. |

### Grammar dialects

| Driver | Dialect | Engine used |
|--------|---------|-------------|
| `huggingface` | xgrammar GBNF | [xgrammar](https://github.com/mlc-ai/xgrammar) compiled into a transformers `LogitsProcessor`. |
| `vllm` | Depends on `structured_outputs_config.backend` (default `xgrammar`). | vLLM's structured outputs pipeline. |
| `llamacpp` | GBNF | `llama_cpp.LlamaGrammar.from_string`. |
| `sglang` | EBNF (near-GBNF but not identical) | Engine-side constraint. |

A `grammar` string written for `llamacpp` is **not guaranteed** to work on `sglang` (character-class shorthand differs) or on `huggingface`/`vllm` (xgrammar has its own GBNF variant). Prefer `json_schema` when portability matters.

## Driver Support Matrix

| Driver | `text` | `json_object` | `json_schema` | `grammar` |
|--------|:------:|:-------------:|:-------------:|:---------:|
| `huggingface` | ✓ | ✓ | ✓ | ✓ |
| `vllm` | ✓ | ✓ | ✓ | ✓ |
| `llamacpp` | ✓ | ✓ | ✓ | ✓ |
| `sglang` | ✓ | ✓ | ✓ | ✓ (EBNF) |

## Combining with `reasoning_parser`

Chat-completion components that set `reasoning_parser` (to extract spans like `<think>...</think>`) can be combined with `response_format`. The engine suppresses the grammar constraint while the model is inside the reasoning span and only activates it once the span closes, so the model can still reason freely before producing structured output.

Each driver requires a specific configuration to enable this behaviour:

### `huggingface`

Works automatically. When `reasoning_parser` is set, the driver wraps the response format in an xgrammar `structural_tag` whose first element consumes any text up to `reasoning_parser.end_tag`, after which the response grammar kicks in. Requires `xgrammar>=0.2.7`.

```yaml
component:
  type: model
  driver: huggingface
  task: chat-completion
  model: { name: Qwen/Qwen3-8B }
  reasoning_parser:
    end_tag: "</think>"

action:
  messages:
    - role: user
      content: What is 2 + 2?
  response_format:
    type: json_schema
    schema:
      type: object
      properties:
        answer: { type: number }
```

### `llamacpp`

Works automatically. When `reasoning_parser` is set, the driver passes `grammar_lazy: True` and a `grammar_triggers` entry matching `reasoning_parser.end_tag` to `llama_cpp`. Requires `llama-cpp-python>=0.3.24`.

```yaml
component:
  type: model
  driver: llamacpp
  task: chat-completion
  model: { name: Qwen/Qwen3-8B-GGUF, file: qwen3-8b-q4.gguf }
  reasoning_parser:
    end_tag: "</think>"

action:
  response_format:
    type: json_schema
    schema: { type: object, properties: { answer: { type: string } } }
  messages: [...]
```

### `vllm`

Requires engine-side configuration: set `structured_outputs_config.enable_in_reasoning: true` and name the engine's own reasoning parser (`deepseek_r1`, `qwen3`, `gpt_oss`, …). model-compose does not auto-wire this because the engine parser name is model-specific. Requires `vllm>=0.11.0`.

```yaml
component:
  type: model
  driver: vllm
  task: chat-completion
  model: { name: deepseek-ai/DeepSeek-R1-Distill-Qwen-7B }
  reasoning_parser:
    end_tag: "</think>"
  options:
    structured_outputs_config:
      backend: xgrammar
      reasoning_parser: deepseek_r1
      enable_in_reasoning: true

action:
  response_format: { type: json_schema, schema: {...} }
  messages: [...]
```

### `sglang`

Requires engine-side configuration: set `reasoning_parser` on the engine options to the parser name SGLang expects (`deepseek-r1`, `qwen3`, `gpt-oss`, …). SGLang's default grammar backend is `xgrammar`, which suppresses constraints inside the reasoning span when the engine parser is set. Requires `sglang>=0.5.4`.

```yaml
component:
  type: model
  driver: sglang
  task: chat-completion
  model: { name: deepseek-ai/DeepSeek-R1-Distill-Qwen-7B }
  reasoning_parser:
    end_tag: "</think>"
  options:
    reasoning_parser: deepseek-r1

action:
  response_format: { type: json_schema, schema: {...} }
  messages: [...]
```

## Streaming

`response_format` is compatible with `streaming: true` on all four drivers. Tokens are emitted incrementally while the engine enforces the constraint one token at a time.

## Limitations

- **`grammar` is not portable.** Rewrite the grammar when switching drivers, or use `json_schema` instead.
- **`huggingface` streaming cost.** xgrammar compilation runs on the first request per schema; subsequent requests reuse the compiled grammar.
- **`vllm` + Qwen3 routing.** With `enable_in_reasoning: true`, Qwen3-family parsers may misroute the structured output into `reasoning_content`. Prefer a DeepSeek-R1 parser for verification until vLLM ships the fix.
- **SGLang EBNF ≠ GBNF.** A grammar string written for `llamacpp` may require small edits (e.g., character-class shorthand) to work with `sglang`.
