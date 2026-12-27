# Data Queue Component

The data queue component provides an in-process FIFO queue that decouples producers and consumers running concurrently in the same controller. It is designed for producer-consumer pipelines where a downstream job needs to begin consuming items before the upstream job has finished producing them — for example, playing synthesized audio chunks while later chunks are still being generated.

## Basic Configuration

```yaml
component:
  id: audio-queue
  type: data-queue
  driver: memory
  max_size: 1
```

## Configuration Options

### Component Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Must be `data-queue` |
| `driver` | string | **required** | Backend driver. Currently only `memory` is supported |
| `max_size` | integer | `0` | Maximum number of items each session queue holds. `0` = unbounded |
| `actions` | array | `[]` | List of data queue actions |

When `max_size > 0`, `enqueue` raises `MemoryDataQueueFullError` on overflow — use a small bound to apply backpressure on the producer. A queue of depth `1` means the producer may be at most one item ahead of the consumer.

### Common Action Configuration

All data queue actions share these common settings:

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Operation method: `enqueue`, `dequeue`, or `discard` |
| `session` | string | `null` | Key that isolates items into an independent sub-queue. Omit to use the shared default queue |

Sessions let a single component instance host many independent queues keyed by, for example, a per-call or per-user identifier.

## Supported Drivers

### Memory

An in-process queue backed by `asyncio.Queue`. Items live only in the controller's memory; nothing is persisted and queues are not shared across processes.

```yaml
component:
  type: data-queue
  driver: memory
  max_size: 1
```

**Characteristics:**

- Process-local: items disappear when the controller stops.
- Per-session bounds: `max_size` applies to each session queue independently.
- Concurrency: safe for concurrent producers and consumers within one controller via the event loop.

## Data Queue Operations

### Enqueue

Append an item to the queue:

```yaml
component:
  type: data-queue
  driver: memory
  action:
    method: enqueue
    session: ${input.call_id}
    item: ${input.chunk}
```

**Enqueue Action Configuration:**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Must be `enqueue` |
| `item` | any | **required** | Value appended to the queue |
| `spread` | boolean | `false` | If `item` is a list or an async iterator, enqueue each element as its own entry |

With `spread: true`, a list or streaming input is unpacked into N independent queue items:

```yaml
action:
  method: enqueue
  session: ${input.call_id}
  item: ${jobs.produce.output}   # list or stream
  spread: true
```

### Dequeue

Return an async iterator that yields items as they become available:

```yaml
component:
  type: data-queue
  driver: memory
  action:
    method: dequeue
    session: ${input.call_id}
    output: ${result}
```

**Dequeue Action Configuration:**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Must be `dequeue` |

The returned iterator waits for new items when the queue is empty. Downstream consumers that iterate over it drain items in FIFO order.

### Discard

Remove a session's queue from the component:

```yaml
component:
  type: data-queue
  driver: memory
  action:
    method: discard
    session: ${input.call_id}
```

**Discard Action Configuration:**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Must be `discard` |

Call `discard` to end a session: a terminator is appended to the queue so any active dequeue iterator drains the remaining items and then exits. Without it, each unique `session` value seen during the controller's lifetime leaves one `asyncio.Queue` behind.

**Behavior:**

- The session is removed from the registry immediately.
- An end-of-stream terminator is appended at the tail of the queue; items already queued remain and are delivered to the consumer first.
- Active dequeue iterators finish their remaining items in order, then exit their `async for` loop.
- If the session key is unknown, `discard` is a no-op (no error).
- If `session` is omitted, the default queue is removed.
- A subsequent action on the same session key creates a fresh queue.

## Sessions

Every action resolves a session string before acting on the queue. When `session` is omitted or empty, the `__default__` queue is used. Otherwise the rendered string selects a per-session queue, created on first use.

Typical patterns:

- **Per-call/request isolation**: `session: ${input.call_id}` gives each caller an independent queue.
- **Shared bus**: omit `session` on both producer and consumer so they share the default queue.
- **Bounded fan-in**: pin producers to one session but set `max_size` so a slow consumer applies backpressure.

Each session queue honors the component-level `max_size` independently.

## Producer-Consumer Pipeline Example

The data queue is well-suited for decoupling two workflow jobs that need to run concurrently, with the queue acting as a bounded buffer between them. The example below runs text-to-speech and audio playback in parallel: sentence N+1 is synthesized while sentence N is still being played.

```yaml
components:
  - id: audio-queue
    type: data-queue
    driver: memory
    max_size: 1               # one sentence of look-ahead

workflows:
  - id: reply
    jobs:
      # Producer: synthesize each sentence and push the audio to the queue.
      - id: synthesize-stream
        type: for-each
        input: ${input.sentences}
        do:
          pipeline:
            steps:
              - component: voice
                action: synthesize
                input:
                  text: ${item}
              - component: audio-queue
                action: enqueue
                input:
                  session: ${input.call_id}
                  item: ${output}

      # Consumer: play audio as items arrive. Runs in parallel with the producer
      # because it does not list `synthesize-stream` in `depends_on`.
      - id: play-stream
        component: phone
        action: speak
        input:
          call_id: ${input.call_id}
          audio:
            component: audio-queue
            action: dequeue
            input:
              session: ${input.call_id}

      # Clean up when the pipeline is done so the session queue does not
      # outlive the call.
      - id: release
        component: audio-queue
        action: discard
        input:
          session: ${input.call_id}
        depends_on: [ synthesize-stream, play-stream ]
```

The `max_size: 1` on the queue applies backpressure to the producer: as soon as the queue holds one item, the next `enqueue` blocks until the consumer drains the current one, so the producer never runs more than one sentence ahead.

## Best Practices

1. **Always `discard` sessions you created**: dynamic session keys (e.g., `${call_id}`) accumulate forever without cleanup. Place a `discard` action on the call-end or workflow-teardown path.
2. **Use `max_size` to bound memory**: `max_size: 0` (unbounded) is appropriate only when the producer is naturally rate-limited. For streaming producers, a small bound (`1`-`8`) doubles as backpressure.
3. **Use sessions for isolation**: never multiplex unrelated producers over the shared default queue — one misbehaving caller then blocks another. Scope each independent flow to its own session.
4. **Discard is idempotent**: calling `discard` on an unknown or already-removed session is safe; it is a no-op.

## Common Use Cases

- **Streaming producer-consumer pipelines**: decoupling synthesis, transcription, or inference from the downstream consumer so they overlap in time.
- **Backpressured dispatch**: using `max_size` to throttle a producer that would otherwise outrun its consumer.
- **Per-call work queues**: isolating state between concurrent callers or requests via session keys.
