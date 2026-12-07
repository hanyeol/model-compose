# Chat Completion Streaming on Vast.ai (HuggingFace, Qwen3.6-35B-A3B)

Streams tokens from **Qwen3.6-35B-A3B** — a 35B-total / 3B-active Mixture-of-Experts
model — served on a remote [Vast.ai](https://vast.ai/) **RTX PRO 6000** (Blackwell,
96 GB) instance via the built-in `huggingface` driver. The job output is a text
stream, so clients see tokens as they are generated instead of waiting for the
full response.

## Overview

This example combines three pieces:

1. **`driver: huggingface`** — loads Qwen3.6 with `transformers` on the remote GPU.
2. **`runtime: vastai`** — the component runs on a Vast.ai instance, created on
   first request and stopped after `idle_timeout`.
3. **`streaming: true` + `${output as stream/text}`** — tokens are emitted over
   the WebSocket as they come off the model.

A `reasoning_parser` strips Qwen3.6's `<think>…</think>` span so the streamed
output is just the user-facing answer; drop that block if you want the raw
reasoning trace.

## Prerequisites

1. A [Vast.ai](https://vast.ai/) account with billing set up.
2. A **network volume** created in the Vast.ai dashboard — **120 GB or larger**.
   Qwen3.6-35B-A3B weights are ~70 GB in bf16; the rest is pip cache and
   tokenizer assets. Note the volume ID.
3. Your [Vast.ai API key](https://cloud.vast.ai/account/).

## Setup

Create a `.env` file in this directory (or export the variables in your shell):

```bash
VASTAI_API_KEY=your-vastai-api-key
VASTAI_VOLUME_ID=your-volume-id
```

Optional overrides:

```bash
VASTAI_GPU_TYPE="RTX PRO 6000"   # default; use the exact catalog name from cloud.vast.ai/create/
VASTAI_GPU_COUNT=1
VASTAI_CLOUD_TYPE=VERIFIED       # VERIFIED | DATACENTER | UNVERIFIED | ALL
```

## Try it

```bash
model-compose up

curl -N -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "input": {
      "system_prompt": "You are a helpful AI assistant.",
      "user_prompt": "Explain quantum computing in simple terms."
    }
  }'
```

`curl -N` disables client-side buffering so tokens appear as they arrive. The
Web UI at http://localhost:8081 renders them incrementally as well.

What happens on the first request:

1. Any orphan instance labeled `mindor-<component>` from a previous session is
   destroyed.
2. Vast.ai is searched for the cheapest RTX PRO 6000 offer matching
   `cloud_type` and the instance is rented. Expect ~30–90 s to reach `running`.
3. The instance installs model-compose into the volume's pip cache and starts
   the IPC worker on the Vast-mapped host port.
4. model-compose connects over `ws://<public_ip>:<mapped_port>`. On the very
   first run, transformers downloads ~70 GB of weights into the volume — this
   can take several minutes depending on your region's egress. Subsequent runs
   reuse the cached weights and load in seconds.
5. Tokens stream back over the WS connection as the model generates them.

Ten minutes after the last request, the instance is stopped (GPU billing
pauses); the volume and cached weights survive. The next request resumes the
same instance in seconds.

## Input / Output

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `system_prompt` | text | No | System message setting the assistant's behavior |
| `user_prompt` | text | Yes | User turn the assistant should respond to |

The job output is a text stream (`${output as stream/text}`); the HTTP response
delivers chunks progressively.

## Customization

### Keep the reasoning trace

Remove the `reasoning_parser` block to stream the raw output, including
`<think>…</think>`. Qwen3.6 defaults to thinking mode; to disable thinking for
a shorter, snappier answer, provide a custom `chat_template` or add the
instruction `/no_think` at the end of the user message.

### Sampling

```yaml
action:
  params:
    temperature: 0.9
    top_p: 0.95
    do_sample: true
```

### Longer context

Qwen3.6-35B-A3B supports 262K tokens natively (YaRN scaling can extend further).
If you raise `max_output_length` and start passing long inputs, watch VRAM — a
single RTX PRO 6000 (96 GB) comfortably handles ~32K bf16 context; past that,
either enable 4-bit quantization or scale out to `gpu_count: 2+` with the
appropriate Vast.ai GPU tier.

### Different GPU

Change `VASTAI_GPU_TYPE` to any name from https://cloud.vast.ai/create/ (e.g.
`H100 SXM`, `H200`). Names are whitespace-separated and must match the catalog
exactly.

## Clean up

- `model-compose down` destroys the instance.
- `model-compose stop` keeps the instance provisioned (just paused), so the
  next `start` resumes it in seconds.
- The network volume is never touched by model-compose; delete it manually
  from the Vast.ai dashboard when you no longer need it.

## Cost sketch

- RTX PRO 6000 verified host: roughly ~$0.70–1.20 / hour while running (varies
  with availability; the spot market fluctuates a lot).
- 120 GB network volume: priced per host, typically a few dollars per month.
- Per-request GPU time for a short chat (a few hundred tokens) is well under a
  minute, so the dominant cost on a cold day is the ~30–90 s instance
  spin-up plus the one-time ~70 GB weight download.

## See Also

- `../huggingface/` — non-streaming HuggingFace variant that runs locally.
- `../vllm-stream/` — the same streaming workflow via the vLLM driver.
- `../../../runtime/vastai-whisper/` — minimal end-to-end check of the Vast.ai
  runtime pipeline with a small (~1.6 GB) model.
