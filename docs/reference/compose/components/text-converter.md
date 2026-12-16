# Text Converter Component

The text converter component transforms text between structural formats — currently HTML → Markdown via the [markdownify](https://github.com/matthewwithanm/python-markdownify) library. Unlike [`text-processor`](text-processor.md), which flattens or truncates text, the converter **preserves structure** — headings stay headings, lists stay lists, links stay links. This is the natural landing step after `web-scraper` when you want to feed clean, structure-preserving text into an LLM or store it as a readable artifact.

## Basic Configuration

```yaml
component:
  type: text-converter
  driver: markdownify
  action:
    text: ${input.html}
    heading_style: atx
```

The `driver` field defaults to `markdownify`, so it may be omitted.

## Configuration Options

### Component Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Must be `text-converter` |
| `driver` | string | `markdownify` | Backend library used for conversion. Currently only `markdownify` is supported. |
| `actions` | array | `[]` | List of conversion actions |

### Common Action Fields

Every driver's action shares these fields:

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `text` | string / array / stream | **required** | Input HTML — a single string, a list of strings (processed element-wise), or an upstream streaming source |
| `batch_size` | integer / string | `null` | Number of input texts processed per batch when `text` is a list or stream |
| `output` | any | `null` | Output variable mapping |

Scalar input yields a scalar result; list/stream input yields a list/stream of results.

## Supported Drivers

### Markdownify

Converts HTML to CommonMark-flavored Markdown via the [markdownify](https://github.com/matthewwithanm/python-markdownify) library (MIT, BeautifulSoup-based). Handles headings, lists, links, images, tables, inline code, fenced code blocks, blockquotes, and emphasis.

**Requires:** `pip install markdownify` (installed on first `model-compose up` when the compose file references this driver).

#### Driver-specific fields

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `heading_style` | string | `atx` | Heading rendering: `atx` (`# Heading`), `atx-closed` (`# Heading #`), `setext` (underlined `===` / `---`, h1-h2 only) |
| `bullets` | string | `*+-` | Bullet characters cycled through for nested list levels |
| `strong_em_symbol` | string | `*` | Symbol used for bold / italic emphasis: `*` or `_` |
| `newline_style` | string | `spaces` | How soft `<br>` line breaks render: `spaces` (two trailing spaces + newline) or `backslash` (`\` + newline) |
| `code_language` | string | `""` | Default language hint applied to fenced code blocks when the HTML doesn't specify one |
| `autolinks` | bool | `true` | Render anchors whose text matches their `href` as `<url>` autolinks |
| `escape_asterisks` | bool | `true` | Escape literal `*` characters in the output |
| `escape_underscores` | bool | `true` | Escape literal `_` characters in the output |
| `strip_tags` | string[] | `null` | HTML tags whose content is stripped out entirely. Mutually exclusive with `convert_tags` |
| `convert_tags` | string[] | `null` | HTML tags that are converted; all others are stripped. Mutually exclusive with `strip_tags` |

Example:

```yaml
component:
  type: text-converter
  action:
    text: ${input.html}
    heading_style: setext
    bullets: "-"
    strong_em_symbol: _
    autolinks: true
    strip_tags: [ script, style, nav, footer ]
```

## Usage Examples

### Webpage → Markdown for LLM input

```yaml
components:
  - id: scrape
    type: web-scraper

  - id: to-md
    type: text-converter

workflows:
  - id: fetch-as-markdown
    jobs:
      - id: fetch
        component: scrape
        input:
          url: ${input.url}
          selector: main
          extract_mode: html

      - id: convert
        component: to-md
        input:
          text: ${jobs.fetch.output}
          strip_tags: [ nav, footer, aside, script, style ]
```

### Batch conversion

Pass a list to convert multiple documents in one action:

```yaml
components:
  - id: converter
    type: text-converter
    action:
      text: ${input.pages as text[]}
      batch_size: 8
```

### Combine with text-processor for length-capped prompt input

`text-converter` preserves structure; chain with [`text-processor`](text-processor.md) to normalize whitespace and enforce a character budget before feeding to an LLM:

```yaml
components:
  - id: to-md
    type: text-converter

  - id: clean
    type: text-processor

workflows:
  - id: prepare-prompt
    jobs:
      - id: convert
        component: to-md
        input: { text: ${input.html} }

      - id: normalize
        component: clean
        input:
          method: normalize
          text: ${jobs.convert.output}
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

## Converter vs. Processor

| Need | Component |
|------|-----------|
| HTML → readable Markdown (headings, lists, links preserved) | `text-converter` + `markdownify` |
| HTML → flat plain text (strip all structure) | `text-processor` + `method: strip` |
| Markdown → flat plain text | `text-processor` + `method: strip, format: markdown` |
| Whitespace / unicode normalization | `text-processor` + `method: normalize` |
| Length capping | `text-processor` + `method: truncate` |
| Regex substitution / redaction | `text-processor` + `method: replace` |
| Join multiple strings | `text-processor` + `method: concat` |

Rule of thumb: **reach for `text-converter` when the output should remain structured** (Markdown is still a format with headings/lists/links). Reach for `text-processor` when you want plain-text or in-place character-level transforms.

## Streaming and Batch Input

When `text` resolves to an upstream streaming component's output (e.g., chunk-by-chunk scrape results), each element is converted independently and the result is streamed. Fragmented text streams (a single logical HTML document delivered in pieces) are automatically collected into a complete string before conversion — the converter operates on whole HTML documents, not partial fragments.

`batch_size` controls how many list / stream items are processed per batch.

## Variable Interpolation

All driver-specific fields support variable interpolation:

```yaml
- id: dynamic-convert
  component: text-converter
  input:
    text: ${input.html}
    heading_style: ${input.heading_style | 'atx'}
    bullets: ${input.bullets | '*+-'}
    strip_tags: ${input.strip_tags | []}
```

## Best Practices

1. **Prefer markdown over plain text for LLM input**: Markdown preserves structure (headings, lists, links) that LLMs use as context cues, usually at the cost of only a few tokens over plain text. Strip to plain only when the structure is actively noise.
2. **Scope with `strip_tags`**: Removing `<nav>`, `<footer>`, `<aside>`, `<script>`, `<style>` up front avoids boilerplate polluting the LLM context. Keep `<main>` or article containers.
3. **`setext` for short docs, `atx` for long ones**: setext (`Title\n=====`) is more human-readable but only supports two heading levels; atx (`# Title`) scales to six.
4. **Chain converter → processor for budgets**: character/token caps belong in `text-processor truncate` — the converter should stay focused on format fidelity.
5. **Scrape with `extract_mode: html` first**: The converter expects HTML; if the scraper already flattened to text, there's nothing structural left to preserve.

## Common Use Cases

- **Web → RAG knowledge base**: convert scraped pages to Markdown before embedding and indexing
- **LLM prompt enrichment**: pass structured documentation (as Markdown) to a model instead of raw HTML
- **Content archival**: store readable Markdown versions of web pages as workflow outputs
- **Documentation ingestion**: ingest HTML-based docs sites into Markdown-native pipelines
- **MCP tool returns**: emit Markdown-shaped responses that Claude Code and other MCP clients render natively
