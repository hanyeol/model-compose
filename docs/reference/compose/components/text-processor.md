# Text Processor Component

The text processor component performs stateless, in-place transformations on text — stripping markup, normalizing whitespace/unicode, truncating to a length budget, regex substitution, and joining multiple strings. It is the common pre- and post-processing surface between scraped pages, LLM prompts, and structured outputs, filling the gap between `text-splitter` (which fragments text) and `text-parser` (which extracts structured values).

## Basic Configuration

```yaml
component:
  type: text-processor
  action:
    method: strip
    text: ${input.html}
    format: html
    keep_links: true
```

## Configuration Options

### Component Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Must be `text-processor` |
| `driver` | string | `native` | Backend implementation. Currently only `native` is supported. |
| `actions` | array | `[]` | List of text processing actions |

### Common Action Configuration

Every method shares these fields:

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Processing method: `strip` \| `normalize` \| `truncate` \| `replace` \| `concat` |
| `text` | string / array / stream | **required** | Input text — a single string, a list of strings (processed element-wise), or an upstream streaming source |
| `batch_size` | integer / string | `null` | Number of input texts processed per batch when `text` is a list or stream |
| `output` | any | `null` | Output variable mapping |

Scalar input yields a scalar result; list/stream input yields a list/stream of results. The `concat` method is the exception — it always collapses its input into a single string regardless of shape.

## Methods

### Strip

Remove markup from HTML or Markdown, returning the surrounding plain text:

```yaml
component:
  type: text-processor
  action:
    method: strip
    text: ${jobs.fetch.output}
    format: html
    keep_links: true
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `format` | string | `html` | Source format: `html` \| `markdown` \| `plain` |
| `keep_links` | bool | `false` | Preserve link URLs — anchors / markdown links render as `text (url)` instead of just the text |
| `collapse_whitespace` | bool | `true` | Collapse runs of whitespace into single spaces and trim surrounding blanks |

- `html` uses a stdlib `html.parser` extractor: `<script>`, `<style>`, `<head>`, `<noscript>`, `<template>` content is dropped entirely; block-level tags (`<p>`, `<div>`, `<h1>`-`<h6>`, `<li>`, `<br>`, ...) become line breaks.
- `markdown` strips fenced code blocks, inline code, images, emphasis, headings, lists, blockquotes, and horizontal rules.
- `plain` only applies the `collapse_whitespace` pass — useful for normalizing already-plain text.

### Normalize

Normalize unicode form and whitespace without changing the text's content:

```yaml
component:
  type: text-processor
  action:
    method: normalize
    text: ${input.text}
    unicode_form: NFKC
    collapse_whitespace: true
    collapse_newlines: true
    strip: true
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `unicode_form` | string | `null` | Unicode normalization form: `NFC` \| `NFD` \| `NFKC` \| `NFKD`. Skip the step when `null` |
| `collapse_whitespace` | bool | `true` | Collapse runs of horizontal whitespace into a single space |
| `collapse_newlines` | bool | `true` | Collapse runs of three or more newlines into a single blank line |
| `strip` | bool | `true` | Trim leading and trailing whitespace |

`NFKC` is typical for LLM input: it folds full-width punctuation/digits, ligatures, and compatibility characters into their ASCII equivalents so downstream tokenizers see a single canonical form.

### Truncate

Cap the text to a character budget, inserting a marker where content is dropped:

```yaml
component:
  type: text-processor
  action:
    method: truncate
    text: ${jobs.to-text.output}
    max_length: 8000
    mode: middle
    suffix: "…[trimmed]…"
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `max_length` | integer | **required** | Maximum output length in characters (non-negative) |
| `mode` | string | `tail` | Which portion to drop when the text exceeds the budget: `head` (keep front, drop end), `tail` (keep end, drop front), `middle` (keep both ends, drop the middle) |
| `suffix` | string | `null` | Marker inserted in place of the dropped portion. Counts against `max_length` |

Text shorter than `max_length` is returned unchanged — the marker is only inserted when truncation actually occurs. If `suffix` is longer than `max_length`, it is clipped to `max_length`. `middle` mode splits the remaining budget evenly between head and tail, placing the marker at the seam.

This method is character-based. For token-aware limits, feed the text through `model-tokenizer` with `method: encode, truncation: true, max_length: N`.

### Replace

Apply a regex substitution:

```yaml
component:
  type: text-processor
  action:
    method: replace
    text: ${input.text}
    pattern: "[0-9]{3}-[0-9]{2}-[0-9]{4}"
    replacement: "[REDACTED]"
    flags: "i"
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `pattern` | string | **required** | Python regex pattern matched against the input |
| `replacement` | string | `""` | Substitution string. Backreferences like `\1` and `\g<name>` are supported |
| `flags` | string | `""` | Combination of `i` (IGNORECASE), `s` (DOTALL), `m` (MULTILINE) |
| `count` | integer | `0` | Maximum number of substitutions; `0` means unlimited |

### Concat

Join multiple texts into a single string. This is an aggregator — list / stream input collapses to one scalar output:

```yaml
component:
  type: text-processor
  action:
    method: concat
    text: ${jobs.split.output}
    separator: "\n\n"
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `separator` | string | `""` | String inserted between adjacent texts when joining |

`None` entries inside the list are filtered out before joining. Scalar input is returned unchanged (nothing to join). Pair with `text-splitter` for "split → process each chunk → join back" pipelines, which the single-template form of `text-renderer` doesn't naturally express.

## Usage Examples

### Webpage → LLM-ready text

```yaml
components:
  - id: clean
    type: text-processor

workflows:
  - id: fetch-and-trim
    jobs:
      - id: fetch
        component: web-scraper
        input: { url: ${input.url}, selector: body, extract_mode: html }

      - id: to-text
        component: clean
        input:
          method: strip
          text: ${jobs.fetch.output}
          format: html
          keep_links: true

      - id: normalize
        component: clean
        input:
          method: normalize
          text: ${jobs.to-text.output}
          unicode_form: NFKC

      - id: trim
        component: clean
        input:
          method: truncate
          text: ${jobs.normalize.output}
          max_length: 8000
          mode: middle
          suffix: "…[trimmed]…"
```

### Redact sensitive patterns before storing

```yaml
- id: redact
  component: text-processor
  input:
    method: replace
    text: ${input.message}
    pattern: "\\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,}\\b"
    replacement: "[email]"
    flags: "i"
```

### Split → per-chunk transform → rejoin

```yaml
workflows:
  - id: normalize-doc
    jobs:
      - id: split
        component: text-splitter
        input:
          text: ${input.doc}
          chunk_size: 500

      - id: normalize-chunks
        component: text-processor
        input:
          method: normalize
          text: ${jobs.split.output}
          unicode_form: NFKC
          strip: true

      - id: merge
        component: text-processor
        input:
          method: concat
          text: ${jobs.normalize-chunks.output}
          separator: "\n\n"
```

The `normalize` step receives a list of chunks and returns a list — `text-processor` applies element-wise by default. `concat` collapses the list back into one document.

## Streaming and Batch Input

When `text` resolves to an upstream streaming component's output, each element is processed independently and the result is streamed. Fragmented text streams (a single logical text delivered in pieces) are automatically collected into a complete string before processing, since all methods operate on whole texts.

`batch_size` controls how many list / stream items are processed per batch — useful when combined with per-call overhead is non-trivial. For `concat`, `batch_size` has no effect since the entire input is aggregated in one pass.

## Variable Interpolation

All fields support variable interpolation, including `method` itself:

```yaml
- id: dynamic
  component: text-processor
  input:
    method: ${input.op | 'normalize'}
    text: ${input.text}
    max_length: ${input.budget as integer | 2000}
    pattern: ${input.redact_pattern}
```

## Best Practices

1. **Compose over complexity**: the five methods are intentionally small — chain `strip → normalize → truncate` rather than reaching for a one-shot "clean this up" option.
2. **Use `NFKC` for LLM input**: full-width punctuation and compatibility characters inflate token counts and hurt tokenizer alignment; one `normalize` pass usually pays for itself.
3. **Prefer `truncate` over trusting token budgets at the edge**: character truncation guarantees your prompt builder won't overflow, even if token estimates are off.
4. **`strip html keep_links=true` before feeding to LLMs**: losing anchor URLs is usually what you want *not* — the URL is often the citation.
5. **Token-aware truncation**: for strict token limits, chain `model-tokenizer` with `truncation: true` instead of `text-processor`'s character budget.
6. **Replace is regex, not template**: for template-style string assembly, use `text-renderer`; `replace` is for pattern substitution.

## Common Use Cases

- **LLM prompt preparation**: strip HTML/markdown from scraped content, normalize, cap length
- **PII redaction**: regex-replace emails, phone numbers, SSNs, IDs before storage or logging
- **Chunk rejoining**: concatenate `text-splitter` output after per-chunk transforms
- **Output cleanup**: normalize whitespace / unicode of model outputs before downstream consumers
- **Budget-safe templates**: truncate user-supplied fields before interpolating into a prompt template
