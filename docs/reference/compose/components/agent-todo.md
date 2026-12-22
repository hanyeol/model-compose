# Agent Todo Component

The agent-todo component provides session-scoped todo-list storage for AI agents. It gives an LLM a durable scratchpad to track multi-step work — each `write` replaces the whole list in one shot, mirroring the Claude Code TodoWrite pattern — and is driver-pluggable so the same declarative surface works with an in-process store, SQLite, or Redis.

## Basic Configuration

```yaml
component:
  type: agent-todo
  storage:
    driver: memory
  max_item_count: 50
  actions:
    - id: write
      method: write
    - id: list
      method: list
```

## Configuration Options

### Component Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | string | **required** | Must be `agent-todo` |
| `storage` | object | `{driver: memory}` | Backend storing per-session todo lists |
| `max_item_count` | int | - | Optional cap on the number of items a session may hold. `write` requests exceeding the cap are rejected before anything is persisted |

### Storage Settings

Backend holding todo lists keyed by `session_id`. Default is the in-process `memory` driver because agent scratchpads are typically short-lived; switch to `sqlite` or `redis` for persistence across restarts or across processes.

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `driver` | string | `memory` | Storage driver: `memory` (default), `sqlite`, `redis` |

#### Memory Storage (Default)

Process-local Python dict. State is lost on restart and not shared across processes. Suitable for ephemeral agent runs where the todo list lives entirely within one agent session.

```yaml
component:
  type: agent-todo
  storage:
    driver: memory
```

#### SQLite Storage

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `path` | string | `.agent-todo.db` | SQLite database file path |

```yaml
component:
  type: agent-todo
  storage:
    driver: sqlite
    path: ./todo.db
```

#### Redis Storage

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `host` | string | `localhost` | Redis host |
| `port` | int | `6379` | Redis port |
| `url` | string | - | Redis URL (use instead of host/port) |
| `password` | string | - | Redis password |
| `database` | int | `0` | Redis database number |
| `secure` | bool | `false` | Whether to use TLS |

```yaml
component:
  type: agent-todo
  storage:
    driver: redis
    host: redis-server
    port: 6379
    password: ${env.REDIS_PASSWORD}
    database: 2
```

## Todo Item Schema

Each item in a session's list has the following fields. Items are stored as opaque dicts — write them as you'd like them read back.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | no | Stable identifier for the item. If omitted on `write`, the component assigns a ULID |
| `content` | string | yes | Human-readable description of the todo entry (non-empty) |
| `status` | enum | no | One of `pending` (default), `in_progress`, `completed` |

## Semantics: Full-List Replace

`write` replaces the session's entire list — there is **no incremental add/update/remove**. This mirrors the LLM-scratchpad pattern:

- To add an item → send the full list plus the new entry.
- To mark one `completed` → send the full list with that one item's `status` changed.
- To remove an item → send the full list without that entry.

The LLM doesn't have to track item IDs across turns; it rewrites the whole list each time. If you need incremental semantics, wrap the component in a workflow that performs its own read-modify-write.

## Actions

### write

Replaces the session's todo list with the provided array. Items without an `id` get a server-assigned ULID. Items with an existing `id` keep it (so a re-write can preserve identity if the LLM chooses). `status` defaults to `pending` when omitted.

Validation (fails before anything is written):
- `todos` must render to a list.
- Each item must be a dict with a non-empty string `content`.
- `status`, if present, must be one of `pending` / `in_progress` / `completed`.
- Total item count must not exceed `max_item_count` (if configured).

**Input:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `session_id` | string | yes | Session identifier |
| `todos` | array | yes | Full todo list to store, replacing any existing entries |

**Output:**

```json
{}
```

### list

Returns the session's current todo list. An optional `status` filter restricts the output to items with that status.

**Input:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `session_id` | string | yes | Session identifier |
| `status` | enum | no | If set, only items whose `status` matches are returned (`pending` / `in_progress` / `completed`) |

**Output:**

```json
[
  {"id": "01J...", "content": "Draft outline", "status": "completed"},
  {"id": "01J...", "content": "Write intro",   "status": "in_progress"},
  {"id": "01J...", "content": "Review",        "status": "pending"}
]
```

Returns `[]` for an unknown session.

### clear

Empties the session's list but keeps the session entry. Subsequent `write` calls against the same `session_id` start from an empty list.

**Input:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `session_id` | string | yes | Session identifier |

**Output:**

```json
{}
```

### delete

Removes the session's entry entirely. Different from `clear` only at the storage level — after `delete` the session row no longer exists (useful for disk-backed drivers where you want to reclaim space or reset identity).

**Input:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `session_id` | string | yes | Session identifier |

**Output:**

```json
{}
```

## Usage Examples

### LLM Scratchpad via an Agent Tool

Expose `write` and `list` as workflow-backed tools so an agent can plan multi-step work and update its state across iterations.

```yaml
components:
  - id: todos
    type: agent-todo
    storage:
      driver: memory
    max_item_count: 30
    actions:
      - id: write
        method: write
      - id: list
        method: list

  - id: planner
    type: agent
    llm:
      component: gpt-4o
    instructions: |
      You plan multi-step work. Use the todos tool to track progress:
      - Call `list_todos` to see current state.
      - Call `write_todos` with the full updated list each time anything
        changes (mark items completed, add new items, reorder, etc.).
    tools:
      - write-todos
      - list-todos
    actions:
      - prompt: ${input.goal}

workflows:
  - id: write-todos
    description: "Replace the whole todo list for this session."
    input:
      - name: todos
        type: array
    jobs:
      - component: todos
        action: write
        input:
          session_id: ${run.id}
          todos: ${input.todos}

  - id: list-todos
    description: "Return the current todo list."
    output: ${jobs.read.output}
    jobs:
      - id: read
        component: todos
        action: list
        input:
          session_id: ${run.id}
```

### Workflow-Driven Progress Tracking

Use the component directly from a workflow without an LLM in the loop — e.g. a pipeline that stages items, marks them in-progress, and finishes them.

```yaml
components:
  - id: tasks
    type: agent-todo
    storage:
      driver: sqlite
      path: ./tasks.db
    actions:
      - id: write
        method: write
      - id: list
        method: list
      - id: clear
        method: clear

workflows:
  - id: seed-tasks
    jobs:
      - component: tasks
        action: write
        input:
          session_id: ${input.run_id}
          todos:
            - { content: "fetch inputs",  status: "pending" }
            - { content: "transform",     status: "pending" }
            - { content: "publish",       status: "pending" }
```

### Shared Redis-Backed Store

Persist the todo list across restarts and share it across processes.

```yaml
component:
  type: agent-todo
  storage:
    driver: redis
    url: ${env.REDIS_URL}
    password: ${env.REDIS_PASSWORD}
  max_item_count: 100
  actions:
    - id: write
      method: write
    - id: list
      method: list
    - id: delete
      method: delete
```

## Best Practices

1. **Pick the storage driver for the lifetime you need**: `memory` for single-run agent scratchpads (fastest, zero setup, lost on restart); `sqlite` for local persistence; `redis` for multi-process or multi-instance setups.
2. **Always send the full list on `write`**: don't try to "patch" by sending only changed items — anything you omit is gone. This is the whole point of the full-replace model.
3. **Use `${run.id}` or a user-scoped key as `session_id`**: one session = one todo list. Sharing a `session_id` across agent runs lets them collaborate; isolating it per run gives each agent its own private scratchpad.
4. **Cap list size with `max_item_count`**: prevents a runaway LLM from blowing up the list. 20–50 is a reasonable default for most agent scratchpads.
5. **Prefer `clear` over `delete` when reusing a session**: `clear` leaves the row intact (cheaper on SQLite/Redis); `delete` removes it entirely and is better for one-off cleanup.
6. **Treat `id` as optional**: let the component assign ULIDs on first write. Only supply your own `id` when you have external identity to preserve (e.g. tying todos back to ticket numbers).
