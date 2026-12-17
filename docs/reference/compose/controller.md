# Controller Configuration Reference

The controller section defines the server configuration for handling requests and managing workflows in model-compose. Controllers serve as the entry point for executing workflows and can be configured as HTTP servers, MCP (Model Context Protocol) servers, or queue subscribers for distributed task processing.

## Basic Structure

```yaml
controller:
  type: http-server | mcp-server | queue-subscriber
  name: optional-controller-name
  host: 0.0.0.0
  port: 8080
  base_path: /api
  origins: "*"
  max_concurrent_count: 1
  threaded: false
  runtime:
    type: native | docker
  queue:
    driver: redis
    url: redis://localhost:6379
  webui:
    driver: gradio | static | dynamic
    host: 0.0.0.0
    port: 8081
```

## Controller Types

### HTTP Server (`http-server`)

Creates an HTTP server that exposes workflows as REST API endpoints.

```yaml
controller:
  type: http-server
  host: 0.0.0.0        # Host address to bind the server to
  port: 8080             # Port number for the HTTP server
  base_path: /api      # Base path prefix for all API routes
  origins: "*"           # CORS allowed origins (comma-separated)
  static:                # Static directories served alongside the API
    - path: /outputs
      base_dir: ./outputs
```

**Example:**
```yaml
controller:
  type: http-server
  port: 8080
  base_path: /api
  webui:
    driver: gradio
    port: 8081
```

#### Static Mounts

The `static` field attaches disk directories as HTTP paths on the same port as the workflow API. Each entry maps a URL `path` prefix to a `base_dir` on disk and is mounted after the API router, so API routes always win on overlap.

```yaml
controller:
  type: http-server
  port: 8080
  base_path: /api
  static:
    - path: /outputs                # Publish workflow artifacts
      base_dir: ./outputs
    - path: /app                    # Host a single-page frontend
      base_dir: ./dist
      index: index.html             # SPA fallback for unknown paths
```

A single mount may also be written as a mapping:

```yaml
controller:
  type: http-server
  static:
    path: /outputs
    base_dir: ./outputs
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `path` | string | **required** | URL path prefix at which the directory is served. Must start with `/`. Must not fall under `base_path`. |
| `base_dir` | string | **required** | Disk directory served under this URL prefix. The controller fails to start if the directory does not exist. |
| `index` | string | `null` | File (relative to `base_dir`) served for directory requests and as a fallback for unknown paths under this mount. Omit for plain file serving. The controller fails to start if the file does not exist. |

**Notes:**

- Without `index`, missing paths return `404` — the safe default for publishing artifacts.
- With `index`, directory requests (`GET /app/`) and unknown paths (`GET /app/some/route`) both serve the index file, enabling SPA client-side routing.
- Static mounts are an `http-server` adapter feature; `mcp-server` and `queue-subscriber` ignore the field.

### MCP Server (`mcp-server`)

Creates an MCP (Model Context Protocol) server for integration with MCP-compatible clients.

```yaml
controller:
  type: mcp-server
  host: 0.0.0.0        # Host address to bind the MCP server to
  port: 8080             # Port number for the MCP server
  base_path: /mcp      # Base path prefix for MCP endpoints
```

**Example:**
```yaml
controller:
  type: mcp-server
  base_path: /mcp
  port: 8080
  webui:
    driver: gradio
    port: 8081
```

**Example — behind a tunnel / reverse proxy:**
```yaml
controller:
  type: mcp-server
  base_path: /mcp
  port: 8080
  allowed_hosts:
    - mcp.example.com
    - '*.example.com'
  allowed_origins:
    - https://mcp.example.com
```

### Queue Subscriber (`queue-subscriber`)

Creates a queue subscriber that consumes tasks from a message queue (e.g., Redis) and executes workflows. Used for distributed worker patterns where multiple model-compose instances process tasks from a shared queue.

```yaml
# Using URL
controller:
  type: queue-subscriber
  driver: redis
  url: redis://localhost:6379

# Using host/port
controller:
  type: queue-subscriber
  driver: redis
  host: localhost
  port: 6379
```

> **Note**: Unlike `http-server` and `mcp-server`, the `queue-subscriber` type does not expose HTTP endpoints. It operates as a background worker that pulls tasks from the queue.

#### Queue Subscriber Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `driver` | string | **required** | Queue backend driver. Currently supported: `redis` |
| `name` | string | `model-compose:tasks` | Base name for task queues. Queue key: `{name}:{workflow_id}`. Result key: `{name}:{workflow_id}:{run_id}` |
| `result_ttl` | integer | `3600` | TTL in seconds for result entries. `0` means no expiry |
| `max_concurrent_count` | integer | `1` | Maximum number of tasks processed concurrently |
| `worker_id` | string | `null` | Unique worker identifier. Auto-generated (ULID) if not set |
| `workflows` | list | `["__default__"]` | Workflow IDs to handle. Each gets its own queue: `{name}:{workflow_id}` |
| `workflow` | string | - | Shorthand for single workflow. Inflated to `workflows: [value]` |

#### Redis Driver Settings

Connection can be configured using either `url` or `host`/`port`/`secure` fields. If both `url` and `host` are provided, validation will fail.

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `url` | string | `null` | Redis connection URL (e.g., `redis://localhost:6379`, `rediss://localhost:6379` for TLS). Mutually exclusive with `host` |
| `host` | string | `localhost` | Redis server hostname or IP address. Mutually exclusive with `url` |
| `port` | integer | `6379` | Redis server port number (1-65535) |
| `secure` | boolean | `false` | Use TLS/SSL for connections (equivalent to `rediss://` protocol) |
| `database` | integer | `0` | Redis database number (0-15) |
| `password` | string | `null` | Redis password. Can also be specified in the URL |
| `pop_timeout` | integer | `1` | BRPOP timeout in seconds before retrying |

#### Data Flow

```
Producer                  Redis                    Worker (queue-subscriber)
   │                        │                              │
   │── LPUSH queue ────────>│                              │
   │                        │<──────── BRPOP queue ────────│
   │                        │                              │── run_workflow()
   │                        │<── SET {name}:{wf}:{rid} ───│
   │                        │<── PUBLISH {name}:{wf}:{rid} │
   │<── GET {name}:{wf}:{rid}│                             │
   │<── SUBSCRIBE {name}:*  │                              │
```

#### Task Message Format (Producer → Queue)

```json
{
  "task_id": "user-task-123",
  "run_id": "01JXYZ...",
  "input": { "text": "Hello" }
}
```

- `task_id`: Logical task identifier (remains the same across retries)
- `run_id`: Execution instance identifier (unique per publish)
- `input`: Workflow input data

#### Result Message Format (Worker → Redis)

```json
{
  "task_id": "user-task-123",
  "run_id": "01JXYZ...",
  "status": "completed",
  "output": { "message": "Hello!" },
  "worker_id": "01JXY..."
}
```

Result status values: `completed`, `failed`, `interrupted`

When `interrupted`, the result includes an `interrupt` field:
```json
{
  "status": "interrupted",
  "interrupt": {
    "job_id": "review-step",
    "run_id": null,
    "phase": "before",
    "message": "Please review before proceeding.",
    "metadata": {}
  }
}
```

#### Redis Key/Channel Reference

| Key/Channel | Type | Description |
|---|---|---|
| `{name}:{workflow_id}` | List | Task queue (LPUSH/BRPOP) |
| `{name}:{workflow_id}:{run_id}` | String | Result storage (with TTL) |
| `{name}:{workflow_id}:{run_id}` | Pub/Sub | Result notification channel |

#### Examples

**Single workflow worker:**
```yaml
controller:
  type: queue-subscriber
  driver: redis
  url: redis://localhost:6379
  workflow: my-workflow
  max_concurrent_count: 3
```

**Multi-workflow worker:**
```yaml
controller:
  type: queue-subscriber
  driver: redis
  url: redis://localhost:6379
  workflows:
    - text-summary
    - translation
  max_concurrent_count: 5
```

**Worker with custom queue and result settings:**
```yaml
controller:
  type: queue-subscriber
  driver: redis
  host: redis.internal
  port: 6379
  password: ${env.REDIS_PASSWORD}
  database: 2
  name: myapp:tasks
  result_ttl: 7200
  worker_id: gpu-worker-01
  workflows:
    - image-generation
  max_concurrent_count: 2
```

**TLS connection using URL:**
```yaml
controller:
  type: queue-subscriber
  driver: redis
  url: rediss://:${env.REDIS_PASSWORD}@redis.internal:6380/2
  workflows:
    - image-generation
  max_concurrent_count: 2
```

**TLS connection using host/port:**
```yaml
controller:
  type: queue-subscriber
  driver: redis
  host: redis.internal
  port: 6380
  secure: true
  password: ${env.REDIS_PASSWORD}
  database: 2
  workflows:
    - image-generation
  max_concurrent_count: 2
```

## Common Configuration Options

### Core Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `name` | string | `null` | Optional name to identify the controller |
| `type` | string | **required** | Controller type: `http-server`, `mcp-server`, or `queue-subscriber` |
| `host` | string | `0.0.0.0` | Host address to bind the server to |
| `port` | integer | `8080` | Port number for the server |
| `base_path` | string | `null` | Base path prefix for all routes/endpoints |

### HTTP Server Specific

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `origins` | string | `"*"` | CORS allowed origins (comma-separated string) |
| `static` | list/object | `[]` | Static directory mounts served alongside the API. See [Static Mounts](#static-mounts). |

### MCP Server Specific

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `transport` | string | `http` | Transport used by the MCP server. One of `http`, `stdio` |
| `disable_dns_rebinding_protection` | boolean | `false` | Skip the DNS-rebinding Host/Origin header check. Set to `true` when fronting the server with a tunnel or reverse proxy that forwards non-localhost Host headers but you cannot enumerate the allowed values. Mutually exclusive with `allowed_hosts` / `allowed_origins`. |
| `allowed_hosts` | list | `null` | Allowed Host header values as glob patterns (e.g., `example.com`, `*.example.com`). Overrides the FastMCP default localhost allow-list. |
| `allowed_origins` | list | `null` | Allowed Origin header values as glob patterns (e.g., `https://example.com`). Overrides the FastMCP default localhost allow-list. |

### Concurrency & Threading

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `max_concurrent_count` | integer | `1` | Maximum number of tasks that can execute concurrently. `0` means unbounded (no queue — every request starts immediately) |
| `threaded` | boolean | `false` | Whether to run tasks in separate threads |

When `max_concurrent_count > 0`, requests that cannot start immediately wait in a priority queue. Each request may carry a `priority` field (one of `lowest`, `low`, `normal`, `high`, `highest`; default `normal`) to influence dispatch order. Higher priority runs first; same priority is FIFO; priority does **not** preempt in-flight tasks — it only reorders the queue. See [Controller Configuration → Priority-Based QoS](../../user-guide/07-controller-configuration.md#priority-based-qos) in the user guide.

### Shutdown

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `shutdown_pending_period` | string/number | `0s` | Duration to stay in the shutdown-pending phase before actual shutdown begins. During this phase `/health` returns `503` while workflow requests are still accepted, allowing upstream traffic routers to drain this instance. |
| `shutdown_timeout` | string/number | `30s` | Maximum time to wait for in-flight tasks to complete before force-cancelling them. |

**Shutdown phases:**

1. **Pending** (only if `shutdown_pending_period > 0`) — `/health` returns `503 { "status": "shutdown_pending" }`. Workflow requests continue to be accepted normally so already-inflight and just-arriving requests can complete while traffic routers observe the failed health check and stop sending new requests.
2. **Shutting down** — new workflow requests are rejected with `503 { "status": "shutting_down" }`. In-flight tasks are given up to `shutdown_timeout` to complete, then any remaining tasks are cancelled.

**Example:**
```yaml
controller:
  type: http-server
  port: 8080
  shutdown_pending_period: 15s   # let load balancer drain traffic
  shutdown_timeout: 30s          # wait up to 30s for in-flight tasks
```

### Runtime Configuration

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `runtime` | object/string | `native` | Runtime environment settings |

**Runtime Options:**
- `native` - Run directly on the host system
- `docker` - Run in Docker containers

**Examples:**
```yaml
# Simple string format
runtime: native

# Object format with additional configuration
runtime:
  type: docker
  # Additional docker-specific options can be added here
```

## Web UI Configuration

The `webui` section configures an optional web interface for interacting with workflows.

### Common Web UI Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `driver` | string | `gradio` | Web UI rendering mode |
| `host` | string | `0.0.0.0` | Host address for the Web UI server |
| `port` | integer | `8081` | Port number for the Web UI |

### Web UI Drivers

#### Gradio (`gradio`)
Creates an interactive web interface using Gradio.

```yaml
webui:
  driver: gradio
  host: 0.0.0.0
  port: 8081
```

#### Static (`static`)
Serves static HTML/CSS/JS files.

```yaml
webui:
  driver: static
  host: 0.0.0.0
  port: 8081
  static_dir: webui    # Directory containing static files
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `static_dir` | string | `webui` | Directory containing static HTML/CSS/JS files |

#### Dynamic (`dynamic`)
Runs a custom web server command.

```yaml
webui:
  driver: dynamic
  host: 0.0.0.0
  port: 8081
  command: npm start              # Command to start the web server
  server_dir: webui/server        # Directory with server source code
  static_dir: webui/static        # Directory with static files
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `command` | string | **required** | Command to start the web UI server |
| `server_dir` | string | `webui/server` | Directory containing server source code and entry point |
| `static_dir` | string | `webui/static` | Directory containing static HTML/CSS/JS files |

## Queue Dispatch Configuration

The `queue` section configures optional queue-based workflow dispatch. When configured, `run_workflow()` delegates execution to remote workers via a message queue instead of running workflows locally. This enables distributed deployment where an HTTP/MCP entry point dispatches work to separate queue-subscriber workers.

```
Client → [HTTP Server] → Redis LPUSH → [Worker A or B] → Redis PUBLISH → [HTTP Server] → Client
         (entry point)                   (queue-subscriber)                 (result)
```

### Common Queue Dispatch Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `driver` | string | **required** | Queue backend driver. Currently supported: `redis` |
| `name` | string | `model-compose:tasks` | Base name for task queues. Queue key: `{name}:{workflow_id}`. Result key: `{name}:{workflow_id}:{run_id}` |
| `timeout` | integer | `0` | Maximum time in seconds to wait for a result from the queue. `0` means no limit |

### Redis Driver Settings

Connection can be configured using either `url` or `host`/`port`/`secure` fields. If both `url` and `host` are provided, validation will fail.

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `url` | string | `null` | Redis connection URL (e.g., `redis://localhost:6379`, `rediss://localhost:6379` for TLS). Mutually exclusive with `host` |
| `host` | string | `localhost` | Redis server hostname or IP address. Mutually exclusive with `url` |
| `port` | integer | `6379` | Redis server port number (1-65535) |
| `secure` | boolean | `false` | Use TLS/SSL for connections (equivalent to `rediss://` protocol) |
| `database` | integer | `0` | Redis database number (0-15) |
| `password` | string | `null` | Redis password. Can also be specified in the URL |

### Examples

**Basic queue dispatch with URL:**
```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  queue:
    driver: redis
    url: redis://localhost:6379
```

**Queue dispatch with host/port:**
```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  queue:
    driver: redis
    host: redis.internal
    port: 6379
    password: ${env.REDIS_PASSWORD}
    database: 2
    name: myapp:tasks
    timeout: 600
```

**TLS connection:**
```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  queue:
    driver: redis
    url: rediss://:${env.REDIS_PASSWORD}@redis.internal:6380/2
```

### Data Flow

```
HTTP/MCP Adapter           ControllerService           Redis              Worker (queue-subscriber)
    │                            │                       │                        │
    │── run_workflow() ────────> │                       │                        │
    │                            │── LPUSH queue ──────> │                        │
    │                            │── SUBSCRIBE result ─> │                        │
    │                            │                       │<──── BRPOP queue ──────│
    │                            │                       │                        │── run_workflow()
    │                            │                       │<── SET+PUBLISH result ─│
    │                            │<── result message ────│                        │
    │<── TaskState ──────────────│                       │                        │
```

> **Note**: The `queue` configuration shares the same message format and Redis key conventions as `queue-subscriber`. The entry point pushes tasks to `{name}:{workflow_id}` and subscribes to `{name}:{workflow_id}:{run_id}` for results. Workers (queue-subscriber) consume from the same queues and publish results to the same keys.

## Complete Examples

### HTTP Server with Gradio UI
```yaml
controller:
  type: http-server
  name: my-api-server
  port: 8080
  base_path: /api
  origins: http://localhost:3000,https://myapp.com
  max_concurrent_count: 5
  threaded: true
  webui:
    driver: gradio
    port: 8081
```

### MCP Server with Static UI
```yaml
controller:
  type: mcp-server
  port: 8080
  base_path: /mcp
  runtime: docker
  webui:
    driver: static
    port: 8081
    static_dir: custom-webui
```

### HTTP Server with Custom Dynamic UI
```yaml
controller:
  type: http-server
  port: 8080
  max_concurrent_count: 10
  webui:
    driver: dynamic
    port: 8081
    command: node server.js
    server_dir: frontend/server
    static_dir: frontend/dist
```

### Queue Subscriber with Redis
```yaml
controller:
  type: queue-subscriber
  driver: redis
  url: redis://localhost:6379
  workflows:
    - image-generation
    - text-summary
  max_concurrent_count: 4
  result_ttl: 3600
```

### Distributed Deployment (Entry Point + Workers)

**Entry point server** (`model-compose.yml` on server A):
```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  queue:
    driver: redis
    url: redis://redis.internal:6379
```

**Worker server** (`model-compose.yml` on server B & C):
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://redis.internal:6379
    max_concurrent_count: 4
```

## Usage Notes

1. **Port Conflicts**: Ensure the controller port and webui port are different to avoid conflicts.

2. **CORS Configuration**: For HTTP servers, configure `origins` appropriately for your client applications.

3. **Concurrency**: Higher `max_concurrent_count` values allow more simultaneous workflow executions but consume more resources.

4. **Base Paths**: Use `base_path` to namespace your API routes, especially useful when running behind a reverse proxy.

5. **Runtime Selection**: Choose `docker` runtime for better isolation, `native` for better performance and simpler deployment.
