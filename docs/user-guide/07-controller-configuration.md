# Chapter 7: Controller Configuration

This chapter covers how to configure model-compose controllers, including HTTP server and MCP server settings, concurrency control, and port management.

---

## 7.1 HTTP Server

The HTTP server controller exposes workflows as REST APIs.

### Basic Structure

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api
```

### Example: Simple Chatbot API

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api

workflow:
  title: Chat with AI
  description: Generate text responses using AI
  input: ${input}
  output: ${output}

component:
  type: http-client
  base_url: https://api.openai.com/v1
  action:
    path: /chat/completions
    method: POST
    headers:
      Authorization: Bearer ${env.OPENAI_API_KEY}
      Content-Type: application/json
    body:
      model: gpt-4o
      messages:
        - role: user
          content: ${input.prompt}
    output:
      message: ${response.choices[0].message.content}
```

### API Endpoints

The HTTP server controller automatically generates the following endpoints:

#### List Workflows
```
GET /api/workflows
GET /api/workflows?include_schema=true
```

Retrieves the list of workflows. Adding the `include_schema=true` parameter also returns input/output schemas for each workflow.

Request example:
```bash
curl http://localhost:8080/api/workflows
```

Response example:
```json
[
  {
    "workflow_id": "chat",
    "title": "Chat with AI",
    "default": true
  }
]
```

With schema request:
```bash
curl http://localhost:8080/api/workflows?include_schema=true
```

Response example:
```json
[
  {
    "workflow_id": "chat",
    "title": "Chat with AI",
    "description": "Generate text responses using AI",
    "input": [
      {
        "name": "prompt",
        "type": "string"
      }
    ],
    "output": [
      {
        "name": "message",
        "type": "string"
      }
    ],
    "default": true
  }
]
```

#### Get Workflow Schema
```
GET /api/workflows/{workflow_id}/schema
```

Retrieves the input/output schema for a specific workflow.

Request example:
```bash
curl http://localhost:8080/api/workflows/chat/schema
```

Response example:
```json
{
  "workflow_id": "chat",
  "title": "Chat with AI",
  "description": "Generate text responses using AI",
  "input": [
    {
      "name": "prompt",
      "type": "string"
    }
  ],
  "output": [
    {
      "name": "message",
      "type": "string"
    }
  ],
  "default": true
}
```

#### Execute Workflow
```
POST /api/workflows/runs
```

Executes a workflow. You can control sync/async execution with the `wait_for_completion` parameter.

Request body parameters:
- `workflow_id` (string, optional): Workflow ID to execute. If omitted, executes the default workflow
- `input` (object, optional): Workflow input data
- `priority` (string, default: `normal`): Scheduling priority — one of `lowest`, `low`, `normal`, `high`, `highest`. See [Priority-Based QoS](#priority-based-qos).
- `wait_for_completion` (boolean, default: true): If true, waits until completion; if false, returns task_id immediately
- `output_only` (boolean, default: false): If true, returns only output data (requires wait_for_completion=true)
- `callback_url` (string, optional): URL to receive a completion event via HTTP POST. Requires `wait_for_completion=false`; mutually exclusive with `subscribe_task`
- `callback_headers` (object, optional): Extra HTTP headers to include on the callback request (e.g. `Authorization`)

##### Synchronous Execution (Default)

Waits until completion and returns the result.

Request example:
```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "chat",
    "input": {
      "prompt": "Hello, AI!"
    },
    "wait_for_completion": true
  }'
```

Response example:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "completed",
  "output": {
    "message": "Hello! How can I help you today?"
  }
}
```

##### output_only Mode

Setting `output_only: true` returns only the output data without task metadata.

Request example:
```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "chat",
    "input": {
      "prompt": "Hello, AI!"
    },
    "wait_for_completion": true,
    "output_only": true
  }'
```

Response example:
```json
{
  "message": "Hello! How can I help you today?"
}
```

##### Asynchronous Execution

Setting `wait_for_completion: false` immediately returns task_id and executes in the background.

Request example:
```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "chat",
    "input": {
      "prompt": "Hello, AI!"
    },
    "wait_for_completion": false
  }'
```

Response example:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "pending"
}
```

##### Callback (Webhook) Mode

Instead of polling `GET /api/tasks/{task_id}`, you can receive a completion notification by supplying a `callback_url`. When the task reaches a terminal state (`completed`, `failed`, or `cancelled`), the server sends an HTTP `POST` to that URL with the task event payload.

Callback mode requires `wait_for_completion: false` and is mutually exclusive with `subscribe_task` (WebSocket subscription). Delivery is best-effort: failures are logged on the server but do not affect the workflow, and there is no automatic retry.

Request example:
```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "chat",
    "input": {
      "prompt": "Hello, AI!"
    },
    "wait_for_completion": false,
    "callback_url": "https://client.example.com/webhooks/model-compose",
    "callback_headers": {
      "Authorization": "Bearer YOUR_TOKEN"
    }
  }'
```

Callback payload (POSTed to `callback_url`):
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "workflow_id": "chat",
  "event": "completed",
  "status": "completed",
  "output": {
    "message": "Hello! How can I help you today?"
  },
  "elapsed": 1.42
}
```

The `event` field is one of `completed`, `failed`, or `cancelled`. Non-terminal events (e.g. `started`, `interrupted`) are not sent to the callback URL.

##### Priority-Based QoS

When the controller runs with a bounded `max_concurrent_count` (greater than `0`), requests that cannot start immediately wait in a priority queue. Each request can carry a `priority` field to influence the order in which queued requests are picked up:

| Value | Meaning |
|-------|---------|
| `lowest` | Run only after everything else of higher priority has started. Good for bulk backfills or cleanup. |
| `low` | Deprioritize relative to interactive traffic. |
| `normal` | Default. |
| `high` | Jump ahead of `normal` traffic — interactive user requests, UI calls. |
| `highest` | Reserve for latency-critical or on-call paths. |

Semantics:
- Higher priority is dispatched first. Within the same priority, requests run in FIFO (submission) order.
- **Priority does not preempt** in-flight tasks — a `highest` request still waits for a worker slot to free up. It only reorders the queue.
- When `max_concurrent_count: 0` (unbounded), there is no queue and `priority` has no effect — every request starts immediately.
- Accepted values are case-sensitive strings; any other value is rejected with HTTP `400`.

Request example:
```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "chat",
    "input": { "prompt": "Hello, AI!" },
    "priority": "high"
  }'
```

#### Get Task Status
```
GET /api/tasks/{task_id}
GET /api/tasks/{task_id}?output_only=true
```

Retrieves the status and result of an asynchronously executed workflow.

Task states:
- `pending`: Waiting (not yet started)
- `processing`: Currently executing
- `interrupted`: Waiting for user input (see [Resume Task](#resume-task))
- `completed`: Successfully completed
- `failed`: Failed during execution

Request example:
```bash
curl http://localhost:8080/api/tasks/01JBQR5KSXM8HNXF7N9VYW3K2T
```

Response when processing:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "processing"
}
```

Response when completed:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "completed",
  "output": {
    "message": "Hello! How can I help you today?"
  }
}
```

Response when interrupted:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "interrupted",
  "interrupt": {
    "job_id": "review-step",
    "run_id": null,
    "phase": "before",
    "message": "Please review the generated content before proceeding.",
    "metadata": { "draft": "..." }
  }
}
```

Response when failed:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "failed",
  "error": "Connection timeout"
}
```

output_only mode:
```bash
curl http://localhost:8080/api/tasks/01JBQR5KSXM8HNXF7N9VYW3K2T?output_only=true
```

Returns HTTP 202 if not completed:
```
HTTP/1.1 202 Accepted
{"detail": "Task is still in progress."}
```

Returns output only when completed:
```json
{
  "message": "Hello! How can I help you today?"
}
```

Returns HTTP 500 if failed:
```
HTTP/1.1 500 Internal Server Error
{"detail": "Connection timeout"}
```

#### Resume Task
```
POST /api/tasks/{task_id}/resume
```

Resumes an interrupted workflow. When a task is in `interrupted` status, send this request to answer one or more pending interrupt points and continue execution.

`state.interrupt` is a list of pending points, each with a stable `id`. The resume body carries a single `answer` object mapping each point's `id` to its answer value. You can answer **all pending points at once** or just a **subset** — unresolved points stay pending and the task remains `interrupted` until every point has been answered.

Request body parameters:
- `answer` (object, optional): A `{ "<point_id>": <answer_value> }` map. Omit (or send `null`) to resolve every pending point with a null answer. Unknown ids are silently ignored.

Request example (answer two pending points):
```bash
curl -X POST http://localhost:8080/api/tasks/01JBQR5KSXM8HNXF7N9VYW3K2T/resume \
  -H "Content-Type: application/json" \
  -d '{
    "answer": {
      "01HZA...": "approved",
      "01HZB...": {"edited": true}
    }
  }'
```

Request example (approve every pending point with a null answer):
```bash
curl -X POST http://localhost:8080/api/tasks/01JBQR5KSXM8HNXF7N9VYW3K2T/resume \
  -H "Content-Type: application/json" \
  -d '{}'
```

Response example (completed):
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "processing"
}
```

After resuming, poll `GET /api/tasks/{task_id}` to check for completion, another interrupt, or failure.

#### Health Check
```
GET /api/health
```

Checks server status.

Response example:
```json
{
  "status": "ok"
}
```

### Asynchronous Execution and Task Queue

#### Task Creation and Tracking

When a workflow is executed, a Task is created internally:

1. **Task Creation**: A unique `task_id` based on ULID is generated when executing a workflow
2. **Task State Tracking**: Tasks have 5 states (`pending`, `processing`, `interrupted`, `completed`, `failed`)
3. **Task Caching**: Completed tasks are cached in memory for 1 hour and can be queried via the `/api/tasks/{task_id}` endpoint

#### Synchronous vs Asynchronous Execution

**Synchronous Execution** (`wait_for_completion: true`, default):
- The HTTP request waits until the workflow completes
- Returns the result immediately upon completion
- Use for simple workflows or when immediate results are needed

**Asynchronous Execution** (`wait_for_completion: false`):
- Immediately returns `task_id` and closes the connection
- The workflow executes in the background
- Query status and results via the `/api/tasks/{task_id}` endpoint
- Suitable for workflows with long execution times

### CORS Configuration

Control HTTP server CORS with the `origins` field.

```yaml
controller:
  adapter:
    type: http-server
    origins: "https://example.com,https://app.example.com"  # Allow specific domains only
```

### Static Mounts

Expose directories on disk as HTTP paths alongside the workflow API, on the same port. Each entry maps a URL `path` to a `base_dir` on disk. Use this to publish workflow artifacts, host a single-page frontend together with the API, or avoid CORS by serving the UI from the same origin as the API.

Serve generated files from a workflow output directory:

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api
    static:
      - path: /outputs
        base_dir: ./outputs
```

With this configuration, a file written to `./outputs/image.png` becomes available at `http://localhost:8080/outputs/image.png`. The workflow API continues to live under `/api/*`.

Host a single-page app (SPA) with client-side routing:

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api
    static:
      - path: /app
        base_dir: ./dist
        index: index.html
```

When `index` is set, directory requests (e.g. `GET /app/`) return that file, and unknown paths under the mount (e.g. `GET /app/some/route`) fall back to it as well, so client-side routes resolve correctly on reload.

A single mount can be written as a mapping instead of a one-item list:

```yaml
controller:
  adapter:
    type: http-server
    static:
      path: /outputs
      base_dir: ./outputs
```

**Field reference:**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `path` | string | **required** | URL path prefix at which the directory is served. Must start with `/` and must not fall under `base_path`. |
| `base_dir` | string | **required** | Disk directory served under this URL prefix. Validated at startup — the controller fails to start if the directory does not exist. |
| `index` | string | `null` | File (relative to `base_dir`) served for directory requests and as a fallback for unknown paths under this mount. Omit for plain file serving (missing paths return `404`). Validated at startup — the controller fails to start if the file does not exist. |

**Notes:**

- Static mounts are attached after the API router, so API routes always take precedence over static files at overlapping paths.
- Without `index`, requests for missing paths return `404` — the safe default for publishing artifacts.
- Static mounts are a feature of the `http-server` adapter only.

---

## 7.2 MCP Server

The MCP (Model Context Protocol) server controller integrates with Claude Desktop and other MCP clients using the Streamable HTTP protocol.

### Basic Structure

```yaml
controller:
  adapter:
    type: mcp-server
    port: 8080
    base_path: /mcp  # Streamable HTTP endpoint path
```

### Example: Content Moderation Tool

```yaml
controller:
  adapter:
    type: mcp-server
    base_path: /mcp
    port: 8080

workflows:
  - id: moderate-text
    title: Moderate Text Content
    description: Check if text content violates content policies
    action: text-moderation
    input:
      text: ${input.text}
    output: ${output}

  - id: moderate-image
    title: Moderate Image Content
    description: Check if image content is safe and appropriate
    action: image-moderation
    input:
      image_url: ${input.image_url}
    output: ${output}

components:
  - id: openai-moderation
    type: http-client
    base_url: https://api.openai.com/v1
    headers:
      Authorization: Bearer ${env.OPENAI_API_KEY}
      Content-Type: application/json
    actions:
      - id: text-moderation
        path: /moderations
        method: POST
        body:
          input: ${input.text}
        output:
          flagged: ${response.results[0].flagged}
          categories: ${response.results[0].categories}
          scores: ${response.results[0].category_scores}

      - id: image-moderation
        path: /moderations
        method: POST
        body:
          input: ${input.image_url}
          model: omni-moderation-latest
        output:
          flagged: ${response.results[0].flagged}
          categories: ${response.results[0].categories}
```

### Transport Security

The MCP server validates the `Host` and `Origin` headers on every request to defend against DNS-rebinding attacks. By default only localhost is allowed, which is what you want for local Claude Desktop usage. When the server sits behind a tunnel (ngrok, Cloudflare Tunnel) or a reverse proxy that forwards external `Host` headers, declare the hostnames it should accept:

```yaml
controller:
  adapter:
    type: mcp-server
    port: 8080
    base_path: /mcp
    allowed_hosts:
      - mcp.example.com
      - '*.example.com'
    allowed_origins:
      - https://mcp.example.com
```

If you cannot enumerate the allowed values up front, set `disable_dns_rebinding_protection: true` to turn the check off entirely — but prefer the allow-list when possible, since it leaves the protection in place. The two settings are mutually exclusive.

### MCP Workflow Features

MCP server workflows have the following characteristics:

- **title**: Tool name displayed in MCP client
- **description**: Tool description (shown in MCP client)
- **action**: Component action ID to connect to
- **input**: Tool input parameter definition

### MCP Client Integration

model-compose's MCP server uses the **Streamable HTTP** protocol (MCP spec 2025-03-26).

**Streamable HTTP Features**:
- **Single Endpoint**: Handles all MCP communication through one HTTP endpoint
- **Bidirectional Communication**: Server can send notifications and requests to client
- **SSE Support**: Optionally uses Server-Sent Events for streaming responses
- **Session Management**: Session tracking via `Mcp-Session-Id` header

> **Note**: Streamable HTTP replaces the previous HTTP+SSE approach (2024-11-05 spec). It provides a single endpoint and enhanced bidirectional communication.

#### Starting the Server

```bash
model-compose up -f model-compose.yml
```

Once the server starts, you can access the MCP server at:
```
http://localhost:8080/mcp
```

#### Client Connection

MCP clients supporting Streamable HTTP can connect to the above URL.

**Connection Information**:
- URL: `http://localhost:8080/mcp` (or your configured host:port and base_path)
- Transport: Streamable HTTP
- Protocol Version: 2025-03-26

**Production Environment**:

For production, it's recommended to use HTTPS when exposing the MCP server externally. You can apply SSL/TLS through a reverse proxy like Nginx or Caddy.

```yaml
# model-compose runs locally with HTTP
controller:
  adapter:
    type: mcp-server
    host: 127.0.0.1
    port: 8080
    base_path: /mcp
```

Nginx reverse proxy configuration example:
```nginx
server {
    listen 443 ssl;
    server_name mcp.example.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location /mcp {
        proxy_pass http://127.0.0.1:8080/mcp;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # SSE streaming support
        proxy_buffering off;
        proxy_cache off;
        proxy_set_header Connection '';
        proxy_http_version 1.1;
        chunked_transfer_encoding off;
    }
}
```

MCP clients connect to:
```
https://mcp.example.com/mcp
```

---

## 7.3 Queue Subscriber

The queue subscriber controller consumes tasks from a message queue (e.g., Redis) and executes workflows. This enables distributed worker patterns where multiple model-compose instances process tasks from a shared queue.

### Basic Structure

```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://localhost:6379
```

### Example: Distributed Image Processing Worker

```yaml
controller:
  max_concurrent_count: 2

  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://localhost:6379
    workflow: image-processing
workflow:
  title: Image Processing
  input: ${input}
  output: ${output}

component:
  type: http-client
  base_url: https://api.openai.com/v1
  action:
    path: /images/generations
    method: POST
    headers:
      Authorization: Bearer ${env.OPENAI_API_KEY}
      Content-Type: application/json
    body:
      model: dall-e-3
      prompt: ${input.prompt}
    output:
      image_url: ${response.data[0].url}
```

### How It Works

1. **Producer** pushes a task message to a Redis list using `LPUSH`
2. **Worker** (queue-subscriber) pops the task using `BRPOP`
3. **Worker** executes the corresponding workflow
4. **Worker** stores the result in Redis (`SET`) and broadcasts via pub/sub (`PUBLISH`)
5. **Producer** retrieves the result using `GET` or `SUBSCRIBE`

### Task Message Format

Producers push JSON messages to the queue:

```json
{
  "task_id": "user-task-123",
  "run_id": "01JXYZ...",
  "input": { "prompt": "A sunset over mountains" }
}
```

- `task_id`: Logical task identifier (remains the same across retries)
- `run_id`: Unique execution instance identifier
- `input`: Workflow input data

### Result Format

After workflow execution, the worker stores and publishes the result:

```json
{
  "task_id": "user-task-123",
  "run_id": "01JXYZ...",
  "status": "completed",
  "output": { "image_url": "https://..." },
  "worker_id": "01JXY..."
}
```

Result status values: `completed`, `failed`, `interrupted`

### Queue and Key Naming

Each workflow gets its own queue using the pattern `{name}:{workflow_id}`:

```
model-compose:tasks:image-processing              ← task queue (Redis List)
model-compose:tasks:image-processing:01JXYZ...    ← result storage (Redis String, with TTL)
model-compose:tasks:image-processing:01JXYZ...    ← result notification (Redis Pub/Sub channel)
```

### Configuration Options

#### Common Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `driver` | string | **required** | Queue backend driver (`redis`) |
| `name` | string | `controller-queue` | Base name for task queues. Queue key: `{name}:{workflow_id}`. Result key: `{name}:{workflow_id}:{run_id}` |
| `result_ttl` | string | `1h` | TTL for result entries (e.g., `"1h"`, `"30m"`). `"0s"` = no expiry |
| `max_concurrent_count` | integer | `1` | Maximum concurrent task processing (must be >= 1) |
| `worker_id` | string | auto | Unique worker identifier (auto-generated ULID) |
| `workflows` | list | `null` | Workflow IDs this worker handles. If unset, all non-private workflows are used. Use `workflow:` (singular) for a single ID. |

#### Redis Driver Settings

Connection can be configured using either `url` or `host`/`port`/`secure`. Both cannot be used together.

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `url` | string | `null` | Redis connection URL (e.g., `redis://localhost:6379`, `rediss://...` for TLS) |
| `host` | string | `localhost` | Redis server hostname or IP address |
| `port` | integer | `6379` | Redis server port number |
| `secure` | boolean | `false` | Use TLS/SSL for connections |
| `database` | integer | `0` | Redis database number (0-15) |
| `password` | string | `null` | Redis password |
| `pop_timeout` | string/number | `1s` | BRPOP timeout before retrying (e.g. `"1s"`, `"500ms"`) |

### Distributed Worker Scenarios

#### Scenario 1: Single Workflow Worker

The simplest setup — one worker type processes one workflow:

```yaml
controller:
  max_concurrent_count: 3
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://localhost:6379
    workflow: text-summary
```

Push tasks:
```bash
redis-cli LPUSH model-compose:tasks:text-summary \
  '{"task_id":"t1","run_id":"r1","input":{"text":"..."}}'
```

#### Scenario 2: Multi-Workflow Worker

A single worker handles multiple workflows:

```yaml
controller:
  max_concurrent_count: 5
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://localhost:6379
    workflows:
      - text-summary
      - translation
```

#### Scenario 3: Specialized Workers

Deploy different workers for different workloads:

```yaml
# GPU server — image generation only
controller:
  max_concurrent_count: 2

  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://shared-redis:6379
    workflow: image-generation
# CPU server — text processing
controller:
  max_concurrent_count: 10
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://shared-redis:6379
    workflows:
      - text-summary
      - translation
```

### Consuming Results

#### Using Pub/Sub (Real-time)

Subscribe to the result channel before pushing the task:

```bash
# Terminal 1: Subscribe
redis-cli SUBSCRIBE model-compose:tasks:my-workflow:run-001

# Terminal 2: Push task
redis-cli LPUSH model-compose:tasks:my-workflow \
  '{"task_id":"t1","run_id":"run-001","input":{}}'
```

#### Using GET (Polling)

Poll the result key after pushing:

```bash
redis-cli GET model-compose:tasks:my-workflow:run-001
```

### Production Configuration

Using host/port:
```yaml
controller:
  max_concurrent_count: 2
  adapter:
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
```

Using URL (with TLS):
```yaml
controller:
  max_concurrent_count: 2
  adapter:
    type: queue-subscriber
    driver: redis
    url: rediss://:${env.REDIS_PASSWORD}@redis.internal:6380/2
    workflows:
      - image-generation
```

> **Note**: The `redis` Python package (`redis>=5.0.0`) must be installed. It is included as a dependency of model-compose.

---

## 7.4 Queue Dispatch (Distributed Deployment)

Queue dispatch enables a distributed deployment pattern where an HTTP/MCP entry point server delegates workflow execution to remote workers via a message queue, instead of running workflows locally.

### Architecture

```
Client → [HTTP Server] → Redis LPUSH → [Worker A or B] → Redis PUBLISH → [HTTP Server] → Client
         (entry point)                   (queue-subscriber)                 (result)
```

### Basic Configuration

**Entry point server** (receives requests, dispatches to queue):
```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  queue:
    driver: redis
    url: redis://localhost:6379
```

**Worker server** (consumes from queue, executes workflows):
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://localhost:6379
```

### How It Works

1. Client sends an HTTP request to the entry point server
2. `ControllerService.run_workflow()` pushes a task to Redis queue via `LPUSH`
3. Entry point subscribes to the result channel via `SUBSCRIBE`
4. A queue-subscriber worker pops the task via `BRPOP` and executes the workflow
5. Worker stores the result (`SET`) and publishes it (`PUBLISH`)
6. Entry point receives the result and returns it to the client

The queue dispatch is **transparent** to adapters — HTTP and MCP server adapters require no changes.

### Configuration Options

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `driver` | string | **required** | Queue backend driver (`redis`) |
| `name` | string | `model-compose:tasks` | Base name for task queues. Queue key: `{name}:{workflow_id}`. Result key: `{name}:{workflow_id}:{run_id}` |
| `timeout` | integer | `0` | Maximum time in seconds to wait for a result. `0` = no limit |

Redis driver settings (`url` or `host`/`port`/`secure`) are the same as [Queue Subscriber](#73-queue-subscriber).

### Example: Distributed Deployment

Three servers: 1 entry point + 2 workers sharing a Redis instance.

**Entry point** (`server-a/model-compose.yml`):
```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  queue:
    driver: redis
    url: redis://redis.internal:6379
```

**Worker 1** (`server-b/model-compose.yml`):
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://redis.internal:6379
    workflow: image-generation
    max_concurrent_count: 2

workflow:
  id: image-generation
  # ... workflow definition
```

**Worker 2** (`server-c/model-compose.yml`):
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://redis.internal:6379
    workflow: image-generation
    max_concurrent_count: 2

workflow:
  id: image-generation
  # ... workflow definition
```

Workers compete for tasks from the same queue — whichever pops first processes it.

---

## 7.5 Queue Streaming

When a workflow produces streaming output (e.g., LLM token-by-token generation), the queue dispatch system automatically delivers chunks in real time from the worker to the dispatcher using Redis Streams. The client receives SSE events as if the workflow were running locally.

### How It Works

```
Client ← SSE ← [Dispatcher] ← XREAD ← Redis Stream ← XADD ← [Worker] ← LLM streaming
```

1. Worker executes a workflow that returns streaming output (AsyncIterator)
2. Worker publishes a `status: "streaming"` message via Pub/Sub with a `stream_key`
3. Worker writes each chunk to a Redis Stream using `XADD`
4. Dispatcher receives the metadata, creates a `RedisStreamIterator`, and returns it as the workflow output
5. HTTP server adapter detects the AsyncIterator and renders it as an SSE response
6. Worker writes a `done` (or `error`) sentinel event to signal completion

### No Configuration Required

Queue streaming works automatically — no additional configuration is needed. If the worker's workflow produces streaming output, chunks are delivered via Redis Streams. If the output is not streaming, the existing JSON result path is used.

The same `name` field generates the stream key by appending `:stream`:

| Key | Pattern | Redis Type |
|-----|---------|------------|
| Queue | `{name}:{workflow_id}` | LIST |
| Result | `{name}:{workflow_id}:{run_id}` | STRING |
| Result channel | `{name}:{workflow_id}:{run_id}` | Pub/Sub |
| **Stream** | `{name}:{workflow_id}:{run_id}:stream` | **STREAM** |

### Example: Streaming Chat via Queue

**Dispatcher** (`dispatcher/model-compose.yml`):
```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api
  queue:
    driver: redis
    host: localhost
    port: 6379
    name: my-queue
  webui:
    driver: gradio
    port: 8081

workflow:
  title: Chat with OpenAI GPT-4o (Streaming via Queue)
  job:
    type: component

component:
  type: workflow
  action:
    workflow: chat
    input:
      prompt: ${input.prompt as text}
    output: ${output as stream/text}
```

**Worker** (`subscriber/model-compose.yml`):
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    host: localhost
    port: 6379
    name: my-queue
    workflows:
      - chat

workflow:
  id: chat
  title: Chat with OpenAI GPT-4o (Streaming)
  job:
    component: openai
    input:
      prompt: ${input.prompt}
    output: ${output as stream/text}

component:
  id: openai
  type: http-client
  base_url: https://api.openai.com/v1
  action:
    path: /chat/completions
    method: POST
    headers:
      Authorization: Bearer ${env.OPENAI_API_KEY}
      Content-Type: application/json
    body:
      model: gpt-4o
      messages:
        - role: user
          content: ${input.prompt as text}
      stream: true
    stream_format: json
    output: ${response[].choices[0].delta.content}
```

**Client request:**
```bash
curl -N -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "input": { "prompt": "Write a short poem about the sea." },
    "output_only": true,
    "wait_for_completion": true
  }'
```

The response streams as SSE:
```
data: The
data:  waves
data:  crash
data:  upon
data:  the
data:  shore
...
```

### Stream Message Format

Each entry in the Redis Stream has an `event` field:

| Event | Fields | Description |
|-------|--------|-------------|
| `chunk` | `event`, `data` | A streaming chunk (JSON or text) |
| `done` | `event` | Stream completed successfully |
| `error` | `event`, `data` | Error occurred, `data` contains the error message |

### Edge Cases

**Worker crash**: If the worker terminates mid-stream without writing a sentinel event, the dispatcher's `RedisStreamIterator` times out based on the queue `timeout` setting. The stream key is cleaned up by Redis TTL (`result_ttl`).

**Client disconnect**: When the client closes the SSE connection, the HTTP server stops iterating the `RedisStreamIterator`. The worker continues writing to the Redis Stream (fire-and-forget) and the stream expires via TTL.

**Non-streaming output**: If the workflow returns a plain result (not an AsyncIterator), the existing JSON result path (`SETEX` + `PUBLISH`) is used. No streaming keys are created.

---

## 7.6 Concurrency Control

The `max_concurrent_count` setting is available for both HTTP and MCP servers, limiting the number of workflows that can execute concurrently at the controller level.

### Basic Configuration

```yaml
controller:
  max_concurrent_count: 5  # Limit to maximum 5 concurrent executions
  adapter:
    type: http-server  # or mcp-server
```

### How It Works

- `max_concurrent_count: 0` (default): Unlimited concurrent execution, task queue disabled
- `max_concurrent_count: 1`: Execute one workflow at a time (sequential execution)
- `max_concurrent_count: N` (N > 1): Execute up to N workflows concurrently, queue when exceeded

When task queue is activated (`max_concurrent_count > 0`):
1. New workflow execution requests are added to the queue
2. Up to `max_concurrent_count` workers fetch tasks from the queue and execute them
3. Even with `wait_for_completion: true`, tasks wait in the queue before execution

### Use Cases

```yaml
# Default: Unlimited
controller:
  max_concurrent_count: 0

  adapter:
    type: http-server
# When GPU resources need to be limited
controller:
  max_concurrent_count: 3  # Limit total workflow execution to 3
  adapter:
    type: http-server
```

### Controller vs Component Level Control

Concurrency control is possible at two levels:

**Controller Level** (`controller.max_concurrent_count`):
- Limits total workflow execution count
- Applied commonly to all workflows
- Use when protecting overall system resources (CPU, memory)

**Component Level** (`component.max_concurrent_count`):
- Limits concurrent calls to a specific component
- A streaming action counts until its stream ends, or until nobody has read the stream for 30 seconds
- Can be set independently for each component
- Use when protecting specific resources like GPU, external API rate limits

Example:
```yaml
controller:
  max_concurrent_count: 0  # Unlimited workflow execution

  adapter:
    type: http-server
components:
  - id: image-model
    type: model
    max_concurrent_count: 2  # Limit to 2 concurrent executions due to GPU memory
    model: stabilityai/stable-diffusion-2-1
    task: image-generation

  - id: openai-api
    type: http-client
    max_concurrent_count: 10  # Limit to 10 considering API rate limit
    base_url: https://api.openai.com/v1
```

**Recommendations**:
- Generally, component-level control provides finer resource management
- Use controller-level control only when preventing overall system overload
- If both levels are set, both limits apply

---

## 7.7 Port and Host Configuration

### Host

Specifies the network interface the controller binds to.

#### Allow Access from Localhost Only (Default)

```yaml
controller:
  adapter:
    type: http-server
    host: 127.0.0.1  # Default
    port: 8080       # Default
```

- Accessible only from the same machine
- Use when running behind a reverse proxy or when security is critical

#### Allow Access from All Interfaces

```yaml
controller:
  adapter:
    type: http-server
    host: 0.0.0.0
    port: 8080
```

- Accessible from external sources
- Use for development environment or when exposing to network

### Port

Specifies the port the controller API server uses.

```yaml
controller:
  adapter:
    type: http-server
    port: 8080  # Default
```

### Base Path

Sets a prefix for all API endpoints.

#### No Base Path (Default)

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
```

Endpoints:
- `POST /workflows/runs`
- `GET /workflows`
- `GET /tasks/{task_id}`

#### With Base Path

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api
```

Endpoints:
- `POST /api/workflows/runs`
- `GET /api/workflows`
- `GET /api/tasks/{task_id}`

### Reverse Proxy Configuration

When running behind a reverse proxy like Nginx or Caddy.

#### model-compose Configuration

```yaml
controller:
  adapter:
    type: http-server
    host: 127.0.0.1  # Accessible from proxy only
    port: 8080
    base_path: /ai   # Match proxy path
```

#### Nginx Configuration Example

```nginx
server {
    listen 80;
    server_name example.com;

    location /ai/ {
        proxy_pass http://127.0.0.1:8080/ai/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Now external access to `http://example.com/ai/workflows/runs` is forwarded by Nginx to internal `http://127.0.0.1:8080/ai/workflows/runs`.

---

## 7.8 Graceful Shutdown

When a controller receives a stop signal (`Ctrl+C`, `model-compose down`, container SIGTERM, or a K8s pod termination), it needs to stop cleanly without dropping in-flight requests or causing client-visible errors. The controller supports a two-phase shutdown that cooperates with upstream load balancers and reverse proxies.

### Shutdown Phases

```
[normal]                                    → /health: 200 ok
                                            → workflow requests: accepted

  (stop signal received)
      ↓
[shutdown_pending, for shutdown_pending_period]
                                            → /health: 503 shutdown_pending
                                            → workflow requests: still accepted
                                            ← load balancer sees unhealthy, drains traffic

      ↓ (after shutdown_pending_period elapses)
[shutting_down]                             → /health: 503 shutting_down
                                            → workflow requests: rejected (503)
                                            → in-flight tasks drain (up to shutdown_timeout)
                                            → components/gateways/listeners stop
```

The `shutdown_pending` phase exists so that traffic routers (load balancers, service meshes, K8s readiness probes) can observe an unhealthy health check and remove this instance from their pool **before** the controller starts rejecting requests. Without it, requests already in-flight or arriving in the small window between the stop signal and the router's next probe would fail with `503`.

### Configuration

| Field | Default | Description |
|-------|---------|-------------|
| `shutdown_pending_period` | `0s` | Duration of the `shutdown_pending` phase. Set to a value slightly longer than your load balancer's failure detection time. |
| `shutdown_timeout` | `30s` | Maximum time to wait for in-flight tasks during the `shutting_down` phase before force-cancelling them. |

**Default (`shutdown_pending_period: 0s`)**: The `shutdown_pending` phase is skipped and the controller goes straight into `shutting_down`. This is fine for local development or when there is no load balancer in front of the controller.

### Basic Example

```yaml
controller:
  type: http-server
  port: 8080
  shutdown_pending_period: 15s   # let LB drain traffic first
  shutdown_timeout: 30s           # then wait up to 30s for in-flight tasks
```

### Kubernetes Example

Combine `shutdown_pending_period` with the pod's readiness probe and `terminationGracePeriodSeconds` so K8s removes the pod from the Service endpoint list before the controller stops accepting requests.

```yaml
# model-compose.yml
controller:
  type: http-server
  port: 8080
  shutdown_pending_period: 15s
  shutdown_timeout: 30s
```

```yaml
# k8s deployment
spec:
  template:
    spec:
      # 15s (pending) + 30s (in-flight drain) + buffer
      terminationGracePeriodSeconds: 60
      containers:
        - name: model-compose
          readinessProbe:
            httpGet:
              path: /health
              port: 8080
            periodSeconds: 5
            failureThreshold: 2   # ~10s to detect unhealthy
```

Here the timeline is:

1. K8s sends `SIGTERM` → controller enters `shutdown_pending` and `/health` starts returning `503`.
2. Within ~10s the kubelet's readiness probe fails twice and K8s removes the pod from the Service endpoints.
3. The remaining `~5s` of the 15s pending period covers propagation to kube-proxy / ingress controllers.
4. Controller enters `shutting_down`, in-flight tasks drain for up to 30s, then the pod exits.

### Health Check Responses

The `/health` endpoint reflects the current shutdown state:

| Phase | Status Code | Body |
|-------|-------------|------|
| Normal | `200` | `{ "status": "ok" }` |
| Shutdown pending | `503` | `{ "status": "shutdown_pending" }` |
| Shutting down | `503` | `{ "status": "shutting_down" }` |

Most load balancers only care about the status code, but the body is useful for debugging and monitoring dashboards.

### Workflow Request Behavior

- During **shutdown_pending**: `POST /workflow` and other workflow endpoints continue to work normally. This is the whole point of the phase.
- During **shutting_down**: workflow requests are rejected with `503 Service Unavailable` (raised as `ShutdownError` internally). Clients should retry against another instance.

### Choosing `shutdown_pending_period`

The right value depends on your traffic router:

- **AWS ALB / NLB target group**: unhealthy threshold × interval, typically 15–30s.
- **K8s readinessProbe**: `periodSeconds × failureThreshold` plus endpoint propagation (~5–10s).
- **HAProxy / Nginx active health checks**: check interval × failure threshold.
- **No load balancer** (local dev, single-instance deploy): `0s` is fine.

Set it to a value **slightly larger** than the observed detection time. Too small and requests will still hit this instance after it starts rejecting; too large only delays shutdown without harm.

---

## 7.9 Controller Best Practices

### 1. Port Configuration by Environment

Use different ports for development, staging, and production:

```yaml
controller:
  adapter:
    type: http-server
    port: ${env.PORT | 8080}  # Environment variable or default 8080
    base_path: /api
```

### 2. Proper CORS Configuration

In production, allow only specific domains:

```yaml
# Development environment
controller:
  adapter:
    type: http-server
    origins: "*"

# Production environment
controller:
  adapter:
    type: http-server
    origins: "https://app.example.com,https://admin.example.com"
```

### 3. Concurrency Limit Configuration

Set appropriate `max_concurrent_count` based on resource usage:

```yaml
# GPU-using workflows - Limited concurrency
controller:
  max_concurrent_count: 2  # Consider GPU memory limits

  adapter:
    type: http-server
    port: 8080
# Lightweight API call workflows - High concurrency
controller:
  max_concurrent_count: 20
  adapter:
    type: http-server
    port: 8080
```

### 4. Utilize Asynchronous Execution

Execute workflows with long execution times asynchronously:

```javascript
// Client code example
async function runLongWorkflow(input) {
  // 1. Start workflow asynchronously
  const response = await fetch('/api/workflows/runs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      workflow_id: 'long-task',
      input: input,
      wait_for_completion: false
    })
  });

  const { task_id } = await response.json();

  // 2. Poll for status
  while (true) {
    const taskResponse = await fetch(`/api/tasks/${task_id}`);
    const task = await taskResponse.json();

    if (task.status === 'completed') {
      return task.output;
    } else if (task.status === 'failed') {
      throw new Error(task.error);
    }

    await new Promise(resolve => setTimeout(resolve, 2000)); // Wait 2 seconds
  }
}
```

### 5. Proper base_path Usage

Set base_path consistently when running behind a reverse proxy:

```yaml
controller:
  adapter:
    type: http-server
    host: 127.0.0.1
    port: 8080
    base_path: /ai-service  # Exactly match proxy path
```

### 6. Utilize output_only

Use `output_only` when you want to reduce API response size:

```yaml
# When task_id is not needed on the client
POST /api/workflows/runs
{
  "workflow_id": "simple-chat",
  "input": { "prompt": "Hello" },
  "wait_for_completion": true,
  "output_only": true
}

# Response: Returns only output without task_id and status
{ "message": "Hello! How can I help?" }
```

---

## Next Steps

Try these:
- Build REST APIs with HTTP server
- Build Streamable HTTP server with MCP server
- Utilize asynchronous execution and task status querying
- Run behind a reverse proxy

---

**Next Chapter**: [8. WebSocket Interface](./08-websocket-interface.md)
