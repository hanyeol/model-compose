# Typed Decision D3 Model Task Example

This example demonstrates how to use vllm-sr's D3-mini model for one-shot typed decisions using model-compose's built-in typed-decision task, returning a chosen value plus per-candidate probabilities for each question in a caller-supplied schema — without generating any free-form text.

## Overview

This workflow provides local, structured decision-making that:

1. **Typed Outputs**: Each question is one of `noul` (yes/no), `choice` (one of N named options), or `score` (an ordered rating scale); the response is guaranteed to be a value from the schema
2. **Per-Question Probabilities**: Returns the model's calibrated probability for every candidate, useful for confidence thresholds and expected-value calculations
3. **No Free-Form Text**: D3's joint schema head scores every allowed option in a single forward pass; there is no JSON generation, no chain-of-thought, no hallucinated options
4. **Request-Time Schema**: The question set, options, and instructions are supplied per call, not baked into the component
5. **Image-Native**: Optional images can accompany the state so decisions can read pixels, not only text
6. **Local Model Execution**: Runs entirely offline on CUDA (recommended), MPS (Apple Silicon), or CPU

## Preparation

### Prerequisites

- model-compose installed and available in your PATH
- One of the supported hardware paths:
  - **NVIDIA GPU on Linux** — recommended; the 4.5B BF16 weights fit comfortably on a consumer GPU with ~11 GB of VRAM (RTX 4090, L4, A10G)
  - **Apple Silicon (Darwin arm64)** — works for smoke tests; expect lower throughput than CUDA
  - **CPU** — supported but slow; intended for schema validation and offline experiments
- Enough disk for the D3-mini snapshot (~9 GB)
- Python 3.10 or newer

### Why D3-mini for Typed Decisions

D3-mini is a 4.5B multimodal decision model built on Qwen3.5-4B with a 0.33B vision encoder and fine-tuned for the "choose one of these" pattern across text and images:

**Benefits:**
- **Smaller Footprint**: At ~11 GB VRAM in BF16, D3-mini fits on a single consumer GPU — practical as a cheap gating decision in front of a heavier generation model
- **Type-Safe Outputs**: The joint schema head scores only the allowed option tokens; producing an option outside the schema is impossible by construction
- **No Parsing**: The response is already a dict of typed values — no JSON grammar to enforce or repair
- **One Forward Pass**: The state and image are encoded once and every question is answered together, so answering N questions on the same state is close to the cost of one
- **Calibrated Probabilities**: Per-question softmax over the option logits gives probabilities suitable for downstream thresholds
- **Three Question Shapes**: `noul` (yes/no), `choice` (named options), and `score` (ordinal levels) cover most classification patterns without prompt engineering

**Trade-offs:**
- **Trust Remote Code**: D3-mini ships its implementation inside the HuggingFace repository; the driver passes `trust_remote_code=True` when loading
- **Pinned Transformers Version**: The model card pins `transformers==5.17.0` exactly; the virtualenv runtime handles this, but a shared environment may need a dedicated venv to avoid conflicts
- **No Raw Logits**: D3's API returns only probabilities; `return_logits` has no effect
- **EXIF Not Applied**: Images are read without applying EXIF rotation; pre-rotate upstream if the orientation metadata is load-bearing

### Environment Configuration

1. Navigate to this example directory:
   ```bash
   cd examples/model-tasks/typed-decision/d3
   ```

2. No additional environment configuration required — the D3-mini checkpoint and dependencies are managed automatically. Set `HF_TOKEN` if you want to use a token-authenticated HuggingFace session; the public weights do not require it.

## How to Run

1. **Start the service:**
   ```bash
   model-compose up
   ```

2. **Run the workflow:**

   **Using API (text-only):**
   ```bash
   # Triage a support message: is it urgent, which category, on a 1-5 severity scale
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "text": "The payment service is down for all customers.",
         "schema": {
           "urgent": {
             "type": "noul",
             "instructions": "Is this an urgent operational incident?",
             "criteria": {
               "true": "A production system is currently unavailable to real users.",
               "false": "Non-blocking issue, question, or feature request."
             }
           },
           "category": {
             "type": "choice",
             "instructions": "Which team owns this?",
             "criteria": {
               "payments": "Billing, checkout, or payment processing.",
               "infra": "Servers, deployment, or platform outages.",
               "product": "UX, feature behavior, or product feedback."
             }
           },
           "severity": {
             "type": "score",
             "instructions": "Rate business impact from 1 (trivial) to 5 (critical).",
             "criteria": [
               "trivial: cosmetic or single-user issue",
               "low: minor inconvenience for a few users",
               "medium: measurable revenue or productivity loss",
               "high: broad customer impact, some workaround exists",
               "critical: total outage with no workaround"
             ]
           }
         }
       }
     }'
   ```

   **Using API (with an image):**
   ```bash
   # Classify a scanned document page by what it is
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "text": "Classify this scanned page.",
         "image": "https://example.com/page.jpg",
         "schema": {
           "page_kind": {
             "type": "choice",
             "instructions": "What is on this page?",
             "criteria": {
               "photograph": "A full-bleed photo of a person, place, or object.",
               "diagram": "A technical diagram, chart, or schematic.",
               "text": "Mostly paragraphs or tables of printed text.",
               "mixed": "A mix of text and figures with neither dominant."
             }
           }
         }
       }
     }'
   ```

   **Using Web UI:**
   - Open the Web UI: http://localhost:8081
   - Fill in `text` with the state to judge
   - Optionally attach an `image`
   - Fill in `schema` with the per-question map (JSON object)
   - Click the "Run Workflow" button

   **Using CLI:**
   ```bash
   model-compose run --input '{
     "text": "The payment service is down for all customers.",
     "schema": {
       "urgent": {"type": "noul", "instructions": "Urgent incident?"},
       "category": {"type": "choice", "instructions": "Which team owns this?", "criteria": {"payments": "", "infra": "", "product": ""}},
       "severity": {"type": "score", "instructions": "Impact 1-5.", "criteria": ["trivial", "low", "medium", "high", "critical"]}
     }
   }'
   ```

## Component Details

### Typed Decision Model Component (Default)
- **Type**: Model component with typed-decision task
- **Purpose**: Local one-shot typed decisions with calibrated candidate probabilities
- **Model**: vllm-sr/d3-mini (loads via `trust_remote_code=True`)
- **Family**: d3
- **Features**:
  - Automatic snapshot download via `huggingface_hub`
  - Device placement forwarded to the component `device` setting (`auto`, `cuda`, `mps`, `cpu`)
  - Optional `precision` is forwarded as `torch_dtype` at load time
  - Per-question option probabilities for `noul`, `choice`, and `score` question types
  - Accepts optional images alongside the state

### Model Information: D3-mini
- **Developer**: vllm-sr
- **Base**: Qwen3.5-4B with a 0.33B vision encoder and a joint schema head trained for typed decisions
- **Parameters**: 4.54B
- **Pipeline Tag**: `image-text-to-text`
- **Modalities**: Text (state) plus optional images; the underlying model also accepts videos but the task surface wires only images for now
- **Capabilities**: `noul` (yes/no), `choice` (named options), `score` (ordinal levels)
- **License**: Apache-2.0

## Workflow Details

### "Typed Decision (D3)" Workflow (Default)

**Description**: One-shot typed decisions from a state (with optional images) and a per-question schema; returns the chosen value plus per-candidate probabilities per question, without generating any free-form text.

#### Job Flow

This example uses a simplified single-component configuration without explicit jobs.

```mermaid
graph TD
    %% Default job (implicit)
    J1((Default<br/>job))

    %% Component
    C1[D3 Typed Decision Model<br/>component]

    %% Job to component connections
    J1 -.-> C1
    C1 -.-> |decision + probabilities| J1

    %% Input/Output
    Input((Input)) --> J1
    J1 --> Output((Output))
```

#### Input Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `text` | text | Yes | - | The state (unstructured text) the model judges. |
| `image` | image | No | - | Optional image accompanying the state; a list of images may be paired per state when `text` is a list. |
| `schema` | json | Yes | - | Map of question id to a per-question spec: `{type: noul, instructions, criteria?: {true?, false?}}`, `{type: choice, instructions, criteria: {name: description, ...}}`, or `{type: score, instructions, criteria: [level1, level2, ...]}`. |

#### Output Format

| Field | Type | Description |
|-------|------|-------------|
| `decision` | json | Chosen value per question. |
| `fields` | json | Per-question detail, populated when `return_probabilities` is on (`fields[qid].scores`). |

Example response body:

```json
{
  "decision": {"urgent": true, "category": "infra", "severity": "high"},
  "fields": {
    "urgent": {"scores": {"yes": 0.94, "no": 0.06}},
    "category": {"scores": {"payments": 0.31, "infra": 0.58, "product": 0.11}},
    "severity": {"scores": {"trivial": 0.01, "low": 0.03, "medium": 0.09, "high": 0.63, "critical": 0.24}}
  }
}
```

Values in `decision`:
- `noul` questions resolve to a boolean (`p(true) >= 0.5`, with `yes`/`no` accepted as the true-side key)
- `choice` questions resolve to the winning option name (D3's own `answer` field)
- `score` questions resolve to the winning level name (D3's own `answer` field)

## System Requirements

### Minimum Requirements
- **RAM**: 16 GB+ system memory
- **VRAM**: ~11 GB for BF16 on a single GPU; smaller GPUs can fall back to `device: cpu` or `device_map="auto"` at the cost of latency
- **Disk Space**: ~9 GB for the D3-mini snapshot
- **CPU**: Modern multi-core processor (used for tokenization and any offloaded layers)
- **Internet**: Required for initial checkpoint download only

### Performance Notes
- The state and image are encoded once and reused across all questions in a single request; latency scales sub-linearly with question count
- On a single RTX 4090 (BF16, one page image of up to 1.6 megapixels, three questions), per-request latency is typically well under a second
- The upstream reference server serializes requests behind a lock; running inside model-compose instead lets the workflow batch inputs without that bottleneck
- Apple Silicon paths work but are not the intended deployment target

## Customization

### Pinning a Device

The driver forwards `device` to the loaded model. `auto` picks the best available accelerator; override when you need a specific device:

```yaml
component:
  device: cuda                           # single GPU; raises if CUDA is unavailable
  # device: mps                          # Apple Silicon
  # device: cpu                          # schema debugging / offline validation
```

### Setting Precision

D3-mini loads in the model's default dtype unless `precision` is set. Set it to pick a specific `torch_dtype` at load time:

```yaml
component:
  precision: bfloat16                    # bfloat16 | float16 | float32
```

### Batching Multiple States

Pass a list to `text` when you have many independent decisions against the same schema; the driver batches them internally one call at a time (D3 processes one record per forward pass):

```yaml
component:
  action:
    text: ${input.texts}                 # list of strings
    schema: ${input.schema}
    batch_size: 1
```

Keep `max_concurrent_count: 1` for the component — D3-mini does not share memory well across concurrent requests on a single GPU.

### Enabling the Fast Attention Path

The upstream model supports an optional `flash-linear-attention` kernel (with `causal_conv1d`) for faster linear-attention layers. The driver does not install these for you; add them to your environment if you want the speedup and are on a supported platform:

```bash
pip install flash-linear-attention causal_conv1d
```

Without them, D3 falls back to a pure-PyTorch implementation with a warning.

## Troubleshooting

### Common Issues

1. **Checkpoint Download Slow**: The first run pulls ~9 GB. Subsequent runs reuse the HuggingFace cache under `~/.cache/huggingface`.
2. **Out of Memory on Load**: BF16 at 4.5B needs ~11 GB VRAM. Switch to `device: cpu` for schema validation when GPU memory is tight.
3. **Transformers Version Conflict**: The driver pins `transformers==5.17.0`. The virtualenv runtime isolates this; if you run outside a venv, reinstall `transformers` to match.
4. **EXIF-Rotated Images Read Sideways**: D3 reads images without applying EXIF orientation; pre-rotate the image upstream if orientation metadata is load-bearing.

### Performance Optimization

- **GPU Placement**: On a sufficient GPU, pin `device: cuda` to avoid device-map overhead
- **Request Concurrency**: Keep `max_concurrent_count: 1` — the model is latency- and memory-bound on a single device
- **Question Descriptions**: Sharper, more distinct option descriptions produce more confident probabilities
- **Question Independence**: D3 scores each question independently in the shared forward pass; enforce cross-question consistency in your workflow, not by trusting model agreement
