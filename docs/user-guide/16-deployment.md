# 16. Deployment

This chapter explains how to run model-compose applications in local environments or deploy them as Docker containers.

---

## 16.1 Local Execution

### 16.1.1 Basic Execution

model-compose runs directly in the local environment using native runtime by default.

**Starting the controller:**

```bash
model-compose up
```

Default behavior:
- Loads `model-compose.yml` from current directory
- Starts services with native runtime
- Runs in foreground mode (log output)
- Exit with Ctrl+C

**Background execution:**

```bash
model-compose up -d
```

In background mode:
- Services run in a separate process
- Stop with `model-compose down`

**Stopping the controller:**

```bash
model-compose down
```

Stop process:
1. Creates `.stop` file
2. Controller detects file (polls every 1 second)
3. Graceful service shutdown
4. Resource cleanup

### 16.1.2 Environment Variable Management

**Using `.env` file:**

```bash
# Create .env file
cat > .env <<EOF
OPENAI_API_KEY=sk-proj-...
MODEL_CACHE_DIR=/models
LOG_LEVEL=info
EOF

# Automatically loads .env file
model-compose up
```

**Custom `.env` file:**

```bash
model-compose up --env-file .env.production
```

**Individual environment variable override:**

```bash
model-compose up -e OPENAI_API_KEY=sk-proj-... -e LOG_LEVEL=debug
```

Environment variable priority:
1. Values passed via `--env` / `-e` flag (highest priority)
2. File specified with `--env-file`
3. Default `.env` file
4. System environment variables

### 16.1.3 Specifying Configuration File

**Using custom configuration file:**

```bash
model-compose up -f custom-compose.yml
```

**Merging multiple configuration files:**

```bash
model-compose up -f base.yml -f override.yml
```

### 16.1.4 Running Workflow Standalone

Run workflow only without controller:

```bash
model-compose run my-workflow --input '{"text": "Hello"}'
```

Features:
- Does not start controller
- Executes workflow once and exits
- Useful for CI/CD pipelines or batch jobs

**Passing input from JSON file:**

```bash
model-compose run my-workflow --input @input.json
```

### 16.1.5 Debugging Options

**Detailed log output:**

Specify logger level in configuration file:

```yaml
controller:
  adapter:
    type: http-server
    port: 8080

logger:
  - type: console
    level: debug        # debug, info, warning, error, critical
```

---

## 16.2 Docker Runtime

### 16.2.1 Basic Docker Configuration

**Simple Docker runtime configuration:**

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  runtime: docker                 # String format
```

This configuration expands to:

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  runtime:
    type: docker
    # Uses default image (auto-build)
```

**Specifying image:**

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  runtime:
    type: docker
    image: my-registry/model-compose:latest
    container_name: my-controller
```

Execution flow:
1. Attempts to pull image from registry
2. Falls back to local build if pull fails
3. Creates and starts container
4. Streams logs (foreground) or detaches (background)

**Port mapping:**

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  runtime:
    type: docker
    ports:
      - "5000:8080"                # host:container
      - 8081                       # Same port (8081:8081)
```

Port formats:
- String: `"host_port:container_port"`
- Integer: `port` (same for host and container)
- Object: Advanced configuration (see below)

### 16.2.2 Advanced Docker Options

**Image build configuration:**

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  runtime:
    type: docker
    build:
      context: .                   # Build context path
      dockerfile: Dockerfile       # Custom Dockerfile
      args:                        # Build arguments
        PYTHON_VERSION: "3.11"
        MODEL_NAME: "llama-2"
      target: production           # Multi-stage build target
      cache_from:                  # Cache images
        - my-registry/cache:latest
      labels:
        app: model-compose
        version: "1.0"
      network: host                # Network mode during build
      pull: true                   # Always pull base images
```

**Advanced port configuration:**

```yaml
controller:
  runtime:
    type: docker
    ports:
      - target: 8080               # Container port
        published: 5000            # Host port
        protocol: tcp              # tcp or udp
        mode: host                 # host or ingress
```

**Network configuration:**

```yaml
controller:
  runtime:
    type: docker
    networks:
      - my-network                 # Connect to existing network
      - bridge                     # Docker default bridge
```

**Container run options:**

```yaml
controller:
  runtime:
    type: docker
    hostname: model-compose-host   # Container hostname
    command:                       # Override CMD
      - python
      - -m
      - mindor.cli.compose
      - up
      - --verbose
    entrypoint: /bin/bash          # Override ENTRYPOINT
    working_dir: /app              # Working directory
    user: "1000:1000"              # User:group ID
```

**Resource limits:**

```yaml
controller:
  runtime:
    type: docker
    mem_limit: 2g                  # Memory limit (512m, 2g, etc.)
    memswap_limit: 4g              # Memory + swap limit
    cpus: "2.0"                    # CPU allocation (0.5, 2.0, etc.)
    cpu_shares: 1024               # Relative CPU weight
```

**Restart policy:**

```yaml
controller:
  runtime:
    type: docker
    restart: always                # no, always, on-failure, unless-stopped
```

Restart policy descriptions:
- `no`: Do not restart (default)
- `always`: Always restart
- `on-failure`: Restart only on error exit
- `unless-stopped`: Restart until manually stopped

**Health check:**

```yaml
controller:
  runtime:
    type: docker
    healthcheck:
      test: [ "CMD", "curl", "-f", "http://localhost:8080/health" ]
      interval: 30s                # Check interval
      timeout: 10s                 # Timeout
      max_retry_count: 3           # Maximum retry count
      start_period: 40s            # Grace period
```

Or simply:

```yaml
controller:
  runtime:
    type: docker
    healthcheck:
      test: "curl -f http://localhost:8080/health || exit 1"
```

**Security options:**

```yaml
controller:
  runtime:
    type: docker
    privileged: false              # Privileged mode (not recommended)
    security_opt:
      - apparmor=unconfined
      - seccomp=unconfined
```

**Logging configuration:**

```yaml
controller:
  runtime:
    type: docker
    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"
```

**Labels:**

```yaml
controller:
  runtime:
    type: docker
    labels:
      environment: production
      team: ml-ops
      version: "1.0.0"
```

### 16.2.3 Volumes and Environment Variables

**Volume mount - simple format:**

```yaml
controller:
  runtime:
    type: docker
    volumes:
      - ./models:/models           # Bind mount
      - ./cache:/cache:ro          # Read-only
      - model-data:/data           # Named volume
```

**Volume mount - detailed format:**

```yaml
controller:
  runtime:
    type: docker
    volumes:
      # Bind mount
      - type: bind
        source: ./models           # Host path
        target: /models            # Container path
        read_only: false
        bind:
          propagation: rprivate

      # Named volume
      - type: volume
        source: model-data         # Volume name
        target: /data
        volume:
          nocopy: false

      # tmpfs (temporary memory)
      - type: tmpfs
        target: /tmp
        tmpfs:
          size: 1073741824         # 1GB (bytes)
          mode: 1777
```

Volume type descriptions:
- `bind`: Mount host directory/file to container
- `volume`: Named volume managed by Docker
- `tmpfs`: Memory-based temporary filesystem (deleted on container stop)

**Environment variable configuration:**

```yaml
controller:
  runtime:
    type: docker
    environment:
      OPENAI_API_KEY: ${env.OPENAI_API_KEY}   # Pass host environment variable
      MODEL_CACHE_DIR: /models
      LOG_LEVEL: info
      WORKERS: 4
```

**Environment variable file:**

```yaml
controller:
  runtime:
    type: docker
    env_file:
      - .env                       # Single file
      - .env.production            # Multiple files
```

---

## 16.3 Docker Container Build and Deployment

### 16.3.1 Automatic Build Process

model-compose automatically builds images when using Docker runtime.

**Build context preparation:**

When running `model-compose up`:
1. Creates `.docker/` directory
2. Copies source code (mindor package)
3. Copies/creates `requirements.txt`
4. Creates `model-compose.yml` (converted to native runtime)
5. Copies webui directories (if configured)
6. Copies Dockerfile or uses default Dockerfile

**Default Dockerfile:**

```dockerfile
FROM ubuntu:22.04

WORKDIR /app

# Install Python 3.11
RUN apt update && apt install -y \
    python3.11 \
    python3.11-venv \
    python3-pip \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Python symlinks
RUN ln -sf /usr/bin/python3.11 /usr/bin/python && \
    ln -sf /usr/bin/python3.11 /usr/bin/python3

# Install base dependencies
RUN python -m pip install --upgrade pip
RUN pip install --no-cache-dir \
    click pyyaml pydantic python-dotenv \
    aiohttp requests fastapi uvicorn \
    'mcp>=1.10.1' pyngrok ulid gradio Pillow

# Install project dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY src .
COPY webui ./webui
COPY model-compose.yml .

# Default command
CMD [ "python", "-m", "mindor.cli.compose", "up" ]
```

### 16.3.2 Using Custom Dockerfile

To use a project-specific Docker image, you can create a custom Dockerfile.

**Project directory structure:**

```
my-project/
├── model-compose.yml    # Workflow configuration
├── Dockerfile           # Custom Docker image
├── requirements.txt     # Python dependencies (optional)
└── .env                 # Environment variables (optional)
```

**Note**: To use a custom Dockerfile, you must explicitly specify it in the `build` section. The Dockerfile can be placed in the project root or any desired location.

**Dockerfile example:**

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt update && apt install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install model-compose
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download models
RUN python -c "from transformers import AutoModel; AutoModel.from_pretrained('bert-base-uncased')"

# Copy application
COPY . .

CMD [ "model-compose", "up" ]
```

**Specifying custom Dockerfile in configuration:**

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  runtime:
    type: docker
    build:
      context: .
      dockerfile: Dockerfile       # Custom Dockerfile
```

### 16.3.3 Multi-stage Build

**Separating development/production:**

```dockerfile
# Stage 1: Build environment
FROM python:3.11 AS builder

WORKDIR /app

COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

COPY src ./src

# Stage 2: Runtime environment
FROM python:3.11-slim AS runtime

WORKDIR /app

# Copy packages from builder
COPY --from=builder /root/.local /root/.local
COPY --from=builder /app/src ./src

# Update PATH
ENV PATH=/root/.local/bin:$PATH

COPY model-compose.yml .

CMD [ "model-compose", "up" ]

# Stage 3: Development environment
FROM runtime AS development

RUN pip install --no-cache-dir pytest black flake8

CMD [ "model-compose", "up", "--verbose" ]
```

**Specifying target in configuration:**

```yaml
# Production
controller:
  runtime:
    type: docker
    build:
      context: .
      target: runtime

---
# Development
controller:
  runtime:
    type: docker
    build:
      context: .
      target: development
```

### 16.3.4 Using Image Registry

**Building and pushing image:**

```bash
# Local build
docker build -t my-registry.com/model-compose:1.0 .

# Push to registry
docker push my-registry.com/model-compose:1.0
```

**Using registry image in configuration:**

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  runtime:
    type: docker
    image: my-registry.com/model-compose:1.0
    container_name: model-compose-prod
```

On execution:
1. Pulls image from registry
2. Creates and starts container
3. Skips local build process

### 16.3.5 Private Registry Authentication

**Docker login:**

```bash
docker login my-registry.com
```

Or with environment variables:

```bash
export DOCKER_USERNAME=myuser
export DOCKER_PASSWORD=mypass
docker login -u $DOCKER_USERNAME -p $DOCKER_PASSWORD my-registry.com
```

**Authentication credentials are stored in `~/.docker/config.json`.**

---

## 16.4 Production Environment Considerations

### 16.4.1 Concurrency Control

**Controller-level concurrency:**

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  max_concurrent_count: 10         # Maximum 10 concurrent workflows
  threaded: false                  # Thread-based execution (default: false)
```

Concurrency settings:
- `max_concurrent_count: 0`: Unlimited (default, use with caution)
- `max_concurrent_count: N`: Maximum N concurrent executions
- `threaded: true`: Run each workflow in separate thread

**Component-level concurrency:**

```yaml
components:
  - id: api-client
    type: http-client
    base_url: https://api.example.com
    max_concurrent_count: 5        # Max 5 concurrent requests for this component
```

### 16.4.2 Resource Limits

**Memory limits:**

```yaml
controller:
  runtime:
    type: docker
    mem_limit: 4g                  # Maximum 4GB memory
    memswap_limit: 6g              # Memory + swap 6GB
```

Memory units:
- `b`: bytes
- `k`: kilobytes
- `m`: megabytes
- `g`: gigabytes

**CPU limits:**

```yaml
controller:
  runtime:
    type: docker
    cpus: "2.0"                    # Maximum 2 CPU cores
    cpu_shares: 1024               # Relative CPU weight
```

CPU settings:
- `cpus`: Absolute CPU limit (0.5 = 50%, 2.0 = 200%)
- `cpu_shares`: Relative weight (default 1024)

### 16.4.3 Restart Policy

**Auto-restart configuration:**

```yaml
controller:
  runtime:
    type: docker
    restart: unless-stopped        # Always restart until manually stopped
```

Production recommendations:
- `always`: Always restart (including system reboot)
- `unless-stopped`: Restart until manually stopped
- `on-failure`: Restart only on error

### 16.4.4 Health Check

**HTTP endpoint health check:**

model-compose provides `/health` endpoint by default.

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  runtime:
    type: docker
    healthcheck:
      test: [ "CMD", "curl", "-f", "http://localhost:8080/health" ]
      interval: 30s
      timeout: 10s
      max_retry_count: 3
      start_period: 40s
```

Health check response:

```json
{
  "status": "ok"
}
```

**Custom health check:**

```yaml
controller:
  runtime:
    type: docker
    healthcheck:
      test: [ "CMD-SHELL", "python -c 'import requests; requests.get(\"http://localhost:8080/health\")' || exit 1" ]
      interval: 20s
```

### 16.4.5 Security Considerations

**Running in non-privileged mode:**

```yaml
controller:
  runtime:
    type: docker
    privileged: false              # Always false recommended
    user: "1000:1000"              # Non-root user
```

**Secret management:**

Passing sensitive information via environment variables:

```yaml
controller:
  runtime:
    type: docker
    environment:
      OPENAI_API_KEY: ${env.OPENAI_API_KEY}     # Injected from host
      DB_PASSWORD: ${env.DB_PASSWORD}
```

On execution:

```bash
export OPENAI_API_KEY=sk-proj-...
export DB_PASSWORD=secret
model-compose up
```

Or using `.env` file (do not commit to repository):

```bash
# .env.production
OPENAI_API_KEY=sk-proj-...
DB_PASSWORD=secret
```

```bash
model-compose up --env-file .env.production
```

**Network isolation:**

```yaml
controller:
  runtime:
    type: docker
    networks:
      - isolated-network           # Use isolated network
```

### 16.4.6 Data Persistence

**Preserving data with volume mounts:**

```yaml
controller:
  runtime:
    type: docker
    volumes:
      - ./data:/data               # Local data directory
      - model-cache:/cache         # Named volume
      - ./logs:/app/logs           # Log directory
```

Creating named volume:

```bash
docker volume create model-cache
```

Checking volumes:

```bash
docker volume ls
docker volume inspect model-cache
```

---

## 16.5 Monitoring and Logging

### 16.5.1 Logger Configuration

**Console logger:**

```yaml
logger:
  - type: console
    level: info                    # debug, info, warning, error, critical
```

Log levels:
- `debug`: All logs (for development)
- `info`: General information (default)
- `warning`: Warning messages
- `error`: Error messages
- `critical`: Critical errors

**File logger:**

```yaml
logger:
  - type: file
    path: ./logs/run.log           # Log file path
    level: info
```

Directories are created automatically.

**Using multiple loggers:**

```yaml
logger:
  - type: console
    level: warning                 # Only warnings to console

  - type: file
    path: ./logs/all.log
    level: debug                   # All logs to file

  - type: file
    path: ./logs/errors.log
    level: error                   # Error-only log
```

### 16.5.2 Docker Container Logs

**Viewing logs in real-time:**

```bash
# Automatic streaming in foreground mode
model-compose up

# Check logs after background execution
docker logs -f <container-name>
```

**Saving logs:**

```yaml
controller:
  runtime:
    type: docker
    container_name: model-compose-prod
    logging:
      driver: json-file
      options:
        max-size: "10m"            # Maximum size per file
        max-file: "5"              # Maximum file count
```

Log location: `/var/lib/docker/containers/<container-id>/<container-id>-json.log`

**Log driver options:**

```yaml
controller:
  runtime:
    type: docker
    logging:
      driver: syslog               # json-file, syslog, journald, gelf, fluentd, etc.
      options:
        syslog-address: "tcp://192.168.0.42:514"
        tag: "model-compose"
```

### 16.5.3 Workflow Execution Logging

**Logging with logger component:**

```yaml
components:
  - id: logger
    type: logger
    level: info

  - id: api-client
    type: http-client
    base_url: https://api.example.com

workflows:
  - id: process-with-logging
    jobs:
      - id: log-start
        component: logger
        input:
          message: "Workflow started: ${context.run_id}"

      - id: api-call
        component: api-client
        input: ${input}

      - id: log-result
        component: logger
        input:
          message: "Result: ${output}"

      - id: log-end
        component: logger
        input:
          message: "Workflow completed"
```

### 16.5.4 Metrics Collection

**Tracking execution time:**

```yaml
workflows:
  - id: timed-workflow
    jobs:
      - id: start-time
        component: shell
        command: echo $(date +%s%3N)       # Millisecond timestamp
        output: ${stdout.trim()}

      - id: process
        component: api-client
        input: ${input}

      - id: end-time
        component: shell
        command: echo $(date +%s%3N)
        output: ${stdout.trim()}

      - id: log-duration
        component: logger
        input:
          message: "Execution time: ${output.end-time - output.start-time}ms"
```

**Performance metrics logging:**

```yaml
workflows:
  - id: metrics-workflow
    jobs:
      - id: api-call
        component: api-client
        input: ${input}

      - id: log-metrics
        component: logger
        input:
          run_id: ${context.run_id}
          status: ${output.status}
          response_time: ${output.response_time_ms}
          tokens_used: ${output.usage.total_tokens}
```

### 16.5.5 External Monitoring Systems

**Prometheus integration example:**

```yaml
components:
  - id: prometheus-push
    type: http-client
    base_url: http://prometheus-pushgateway:9091
    path: /metrics/job/model-compose
    method: POST
    headers:
      Content-Type: text/plain

workflows:
  - id: monitored-workflow
    jobs:
      - id: process
        component: my-component
        input: ${input}

      - id: push-metrics
        component: prometheus-push
        input:
          body: |
            workflow_execution_duration_seconds ${output.duration}
            workflow_execution_total 1
```

**Log aggregation system (ELK Stack):**

```yaml
controller:
  runtime:
    type: docker
    logging:
      driver: gelf                 # Graylog Extended Log Format
      options:
        gelf-address: "udp://logstash:12201"
        tag: "model-compose"
        labels: "environment,service"
    labels:
      environment: production
      service: model-compose
```

### 16.5.6 Tracer Configuration

Tracers send structured tracing data from workflow and job executions to external observability tools like Langfuse.

**Basic Langfuse tracer:**

```yaml
tracer:
  driver: langfuse
  public_key: ${env.LANGFUSE_PUBLIC_KEY}
  secret_key: ${env.LANGFUSE_SECRET_KEY}
```

This sends workflow-level and job-level traces to Langfuse Cloud.

**Self-hosted Langfuse:**

```yaml
tracer:
  driver: langfuse
  public_key: ${env.LANGFUSE_PUBLIC_KEY}
  secret_key: ${env.LANGFUSE_SECRET_KEY}
  base_url: http://localhost:3000
```

**Capture settings:**

```yaml
tracer:
  driver: langfuse
  public_key: ${env.LANGFUSE_PUBLIC_KEY}
  secret_key: ${env.LANGFUSE_SECRET_KEY}
  capture:
    input: true
    output: true
    redact_keys:                     # Redact sensitive keys
      - Authorization
      - api_key
    max_payload_bytes: 1048576       # 1MB limit
```

Capture settings:
- `input`: Include input data in traces (default: `true`)
- `output`: Include output data in traces (default: `true`)
- `redact_keys`: Keys to replace with `[redacted]` (case-insensitive, recursive)
- `max_payload_bytes`: Max payload size; exceeded payloads replaced with `[truncated]`

**Session grouping:**

```bash
model-compose run chat --session-id my-session -i '{"prompt": "hello"}'
```

Traces with the same `session_id` are grouped together in Langfuse UI.

**Key behaviors:**
- Tracer events are non-blocking (queued and sent asynchronously)
- Tracer failures never impact workflow execution
- `langfuse>=4.0` is installed automatically on first use

---

## 16.6 RunPod Machines

Runs one or more components on a shared [RunPod](https://www.runpod.io/) GPU pod.
A RunPod pod is declared as a **machine** under the top-level `machines:`
block and referenced from a component via `runtime.remote: <machine-id>`.
The component's inputs/outputs still flow through model-compose on your local
host; only the heavy compute (model weights, inference, GPU memory) lives
in the pod. Billing is paused automatically between requests via
`idle_timeout`.

### 16.6.1 How It Works

A RunPod pod is declared once as a **machine** under the top-level
`machines:` block, then any `process` or `virtualenv` runtime can target
it by setting `remote: <machine-id>`. Multiple components can share one
pod; the pod is provisioned on first `up` and refcounted across components.

When `model-compose up` first touches a component whose `runtime.remote`
points at a RunPod machine, model-compose:

1. Reclaims any orphan pod named `mindor-<machine_id>` from a previous
   session (crash or restart). The network volume survives, so model
   weights are preserved.
2. Calls RunPod's API (via `runpod-python` SDK) to create a new pod
   with the configured GPU, image, and mounted network volume.
3. The pod boots the CUDA base image, receives the host-side mindor
   source via HTTP upload into `/workspace/.mindor-src/`, installs
   bootstrap requirements, and starts an **in-machine dispatcher**
   (`python -m mindor.core.machine.dispatcher`) that listens on
   `worker_port` for WebSocket IPC.
4. For each component that opens a channel, the host connects to
   `wss://<pod_id>-<port>.proxy.runpod.net`, authenticated with a
   per-session bearer token. The dispatcher spawns one worker subprocess
   per connection running `mindor.core.component.runtime.machine.worker`.
5. If the component's runtime is `virtualenv`, the worker provisions a
   per-component venv under `/workspace/.venvs/{venv_label}/` and
   re-execs into its Python. `process` runtimes run under the pod's
   system Python directly.

After the last in-flight request completes and `idle_timeout` elapses,
model-compose issues `stop_pod` so GPU billing pauses. The next request
resumes the same pod (seconds, not minutes) with its network volume still
attached — model weights do not re-download.

### 16.6.2 Basic Configuration

**Minimum viable RunPod setup:**

```yaml
machines:
  - id: gpu-h100
    type: runpod
    api_key: ${env.RUNPOD_API_KEY}
    gpu_type: NVIDIA H100 PCIe        # exact catalog name from RunPod
    gpu_count: 4
    network_volume_id: vol_abc123     # pre-created in RunPod dashboard

components:
  - type: model
    task: text-to-video
    driver: custom
    family: minimax-h3
    model: MiniMaxAI/MiniMax-H3
    runtime:
      type: process
      remote: gpu-h100
```

Required machine fields:

- `api_key` — RunPod API key; usually sourced from env.
- `gpu_type` — exact string from RunPod's GPU catalog
  (e.g. `NVIDIA H100 PCIe`, `NVIDIA A100 80GB PCIe`,
  `NVIDIA GeForce RTX 4090`). Slugs will not resolve.

Optional but recommended:

- `network_volume_id` — persistent storage for model weights. Without it,
  each fresh pod re-downloads the model into ephemeral disk.

### 16.6.3 Full Configuration

```yaml
machines:
  - id: gpu-h100
    type: runpod
    api_key: ${env.RUNPOD_API_KEY}

    # Pod spec
    gpu_type: NVIDIA H100 PCIe
    gpu_count: 4
    cloud_type: SECURE                # SECURE | COMMUNITY | ALL
    data_center_id: US-OR-1           # ignored if network_volume_id forces placement

    # Image (defaults to pytorch/pytorch:*-cuda*-cudnn*-runtime)
    image: pytorch/pytorch:2.4.0-cuda12.4-cudnn9-runtime

    # Storage
    network_volume_id: vol_abc123
    volume_mount_path: /workspace     # default; also where pip cache lives
    container_disk_gb: 20

    # Networking
    worker_port: 8000                 # exposed via the RunPod HTTPS proxy

    # Extra env injected into the pod container
    environment:
      HF_TOKEN: ${env.HF_TOKEN}

    # Lifecycle
    idle_timeout: 15m                 # stop_pod this long after last request
    start_timeout: 30m                # time budget for pod to reach RUNNING + WS up
    stop_timeout: 2m                  # grace period for stop_pod

components:
  - type: model
    task: text-to-video
    driver: custom
    family: minimax-h3
    model: MiniMaxAI/MiniMax-H3
    runtime:
      type: process                   # or: virtualenv (per-component venv on the pod)
      remote: gpu-h100
```

### 16.6.4 Field Reference

| Field | Type | Default | Description |
|---|---|---|---|
| `api_key` | string | — | **Required.** RunPod API key. |
| `gpu_type` | string | — | **Required.** Exact RunPod GPU catalog name. |
| `gpu_count` | int | `1` | Number of GPUs attached to the pod. |
| `cloud_type` | enum | `SECURE` | `SECURE` (stable, ~70% premium) \| `COMMUNITY` (cheaper, less reliable) \| `ALL`. |
| `data_center_id` | string | `null` | Preferred DC; overridden if a network volume forces placement. |
| `image` | string | `pytorch/pytorch:2.4.0-cuda12.4-cudnn9-runtime` | Pod container image. |
| `network_volume_id` | string | `null` | ID of a RunPod network volume to mount. Highly recommended. |
| `volume_mount_path` | string | `/workspace` | Mount path for the network volume. |
| `container_disk_gb` | int | `20` | Ephemeral root disk size. |
| `worker_port` | int | `8000` | Pod port exposed as `wss://<pod_id>-<port>.proxy.runpod.net`. |
| `environment` | map | `null` | Extra env vars for the pod container. |
| `idle_timeout` | duration | `15m` | Pod stop delay after the last request. `0s` disables auto-stop. |
| `start_timeout` | duration | `10m` | Max time for pod boot + WS attach before failure. |
| `stop_timeout` | duration | `2m` | Graceful stop deadline. |

### 16.6.5 Lifecycle and Billing Safeguards

RunPod pods follow the standard `setup / start / stop / teardown`
lifecycle, aligned with `docker-compose up / create / start / stop / down`:

- **`setup` (at `model-compose up`).** Reclaims orphan pods from previous
  sessions, creates the pod, then immediately stops it. The pod ends up
  `STOPPED` with its bootstrap already baked in — the slow create
  (minutes) is paid once up front, not on every `start`.
- **`start`.** Resumes the `STOPPED` pod to `RUNNING` (seconds) and
  attaches the WS proxy. The network volume stays mounted so model
  weights are already warm.
- **`stop`.** Detaches the proxy and `stop_pod`s. The pod stays
  provisioned on the account so the next `start` is another cheap resume.
- **`teardown` (at `model-compose down`).** `terminate_pod` — the pod is
  gone after this returns.

Because pods are billed by the second, additional guardrails prevent
runaway cost:

- **Idle stop with retry.** When `idle_timeout` elapses, `stop_pod` is
  called with bounded exponential backoff (3 attempts). After the final
  failed attempt, an `ERROR` log line names the pod id so the operator
  can clean up from the RunPod dashboard. The next `run` lazily resumes
  through the same `start` path.
- **Attach-failure cleanup.** If the pod reaches `RUNNING` but the WS
  handshake fails (bootstrap crashed, network glitch), the pod is
  immediately `terminate`d — not stopped — because a resumed broken
  container would hit the same error.
- **Setup-failure cleanup.** If `setup` creates a pod but cannot stop
  it, the pod is `terminate`d so a failed `up` cannot leak billing.
- **Orphan reclaim at setup.** Before provisioning a fresh pod, model-compose
  lists pods on the account and terminates any whose name matches
  `mindor-<component_id>`. This covers crash recovery and process restarts
  where a previous session's pod outlived the parent.
- **Shared-secret auth.** The WS endpoint on `*.proxy.runpod.net` is
  public the moment the pod is `RUNNING`. Every session uses a fresh
  random bearer token injected into the pod's env; connections without
  the correct `Authorization: Bearer <token>` header are rejected at
  the WS upgrade.

### 16.6.6 Network Volumes

Network volumes carry two benefits over the pod's ephemeral disk:

1. **Model persistence.** Weights downloaded by HuggingFace cache survive
   `stop_pod` and `terminate_pod`, so re-launch is seconds instead of
   minutes.
2. **pip cache.** The bootstrap script caches wheels at
   `/workspace/.pip-cache`, so re-installing model-compose on a resumed
   pod skips the slow dependency build.

Create a volume in the RunPod dashboard, note the ID, and reference it:

```yaml
machines:
  - id: gpu-h100
    type: runpod
    # ...
    network_volume_id: vol_abc123
    volume_mount_path: /workspace    # where it mounts in the pod
```

The network volume lives in one data center; any pod using it is pinned
to that DC regardless of `data_center_id`.

### 16.6.7 When RunPod Doesn't Fit

The RunPod runtime assumes long-lived, GPU-heavy components that justify
the ~30–120s cold-start cost. Prefer other runtimes when:

- The component is CPU-only — use `native`, `process`, or `docker`.
- You need sub-second latency on cold requests — keep the component on a
  local GPU with `embedded` or `process`.
- You want to run many short-lived components in parallel — the per-pod
  provisioning overhead dominates. Batch requests into one component
  instead.

---

## 16.7 Vast.ai Machines

Runs one or more components on a shared [Vast.ai](https://vast.ai/) GPU
instance. Same declarative shape as RunPod — the Vast instance is a
**machine** under the top-level `machines:` block and components target
it via `runtime.remote: <machine-id>`. The controller lives on your
local host and only the heavy compute runs remotely, but on Vast's
peer/datacenter marketplace, which is typically ~30–50% cheaper for the
same GPU and reaches down to consumer cards (4090/5090) that RunPod does
not list. Billing is paused automatically between requests via
`idle_timeout`.

### 16.7.1 How It Works

When `model-compose up` first touches a component whose `runtime.remote`
points at a Vast.ai machine, model-compose:

1. Reclaims any orphan instance labeled `mindor-<machine_id>` from a
   previous session (crash or restart) by destroying it. The network
   volume survives, so model weights are preserved.
2. Searches the Vast.ai marketplace via the official `vastai` SDK for
   the cheapest offer matching the configured GPU, host tier, and
   price ceiling. When `network_volume_id` is set, the search is pinned
   to the volume's host — Vast volumes are machine-local.
3. Rents the chosen offer with the configured image and links the
   network volume (when provided) at `volume_mount_path`.
4. The instance boots the CUDA base image, receives the host-side mindor
   source via HTTP upload into `/workspace/.mindor-src/`, installs
   bootstrap requirements, and starts the **in-machine dispatcher**
   on the configured port, which Vast exposes via a host port mapping.
5. For each component that opens a channel, the host connects to
   `ws://<public_ip>:<mapped_port>`, authenticated with a per-session
   bearer token. The dispatcher spawns one worker subprocess per
   connection.
6. If the component's runtime is `virtualenv`, the worker provisions a
   per-component venv under `/workspace/.venvs/{venv_label}/` and
   re-execs into its Python.

After the last in-flight request completes and `idle_timeout` elapses,
model-compose issues `stop_instance` so GPU billing pauses. The next
request resumes the same instance (seconds, not minutes) with its
network volume still linked — model weights do not re-download.

### 16.7.2 Basic Configuration

**Minimum viable Vast.ai setup:**

```yaml
machines:
  - id: gpu-4090
    type: vastai
    api_key: ${env.VASTAI_API_KEY}
    gpu_type: RTX 4090              # Vast.ai GPU name; spaces allowed
    network_volume_id: 58912451     # pre-created via `vastai create volume`

components:
  - type: model
    task: speech-to-text
    driver: huggingface
    architecture: whisper
    model: openai/whisper-large-v3-turbo
    runtime:
      type: process
      remote: gpu-4090
```

Required fields:

- `api_key` — Vast.ai API key; usually sourced from env.
- `gpu_type` — Vast GPU catalog name (e.g. `RTX 4090`, `H100 SXM`,
  `H100 PCIE`, `A100 80GB`). Spaces are allowed; the client encodes
  them for the marketplace query grammar.

Optional but recommended:

- `network_volume_id` — persistent storage for model weights. Without
  it, each fresh instance re-downloads the model into ephemeral disk.
  Vast network volumes are **machine-local** (unlike RunPod's
  datacenter-wide volumes), so setting this field also pins the
  marketplace search to that host.

### 16.7.3 Full Configuration

```yaml
machines:
  - id: gpu-h100
    type: vastai
    api_key: ${env.VASTAI_API_KEY}

    # Instance spec
    gpu_type: H100 SXM
    gpu_count: 1
    cloud_type: VERIFIED              # DATACENTER | VERIFIED | UNVERIFIED | ALL
    max_price: 3.00                   # $/hr ceiling; offers above are skipped

    # Image (defaults to pytorch/pytorch:*-cuda*-cudnn*-runtime)
    image: pytorch/pytorch:2.4.0-cuda12.4-cudnn9-runtime

    # Storage
    network_volume_id: 58912451
    volume_mount_path: /workspace     # default; also where pip cache lives
    container_disk_gb: 20

    # Networking
    worker_port: 8000                 # exposed via Vast's host port mapping

    # Extra env injected into the instance container
    environment:
      HF_TOKEN: ${env.HF_TOKEN}

    # Lifecycle
    idle_timeout: 15m                 # stop_instance this long after last request
    start_timeout: 30m                # time budget for instance to reach running + WS up
    stop_timeout: 2m                  # grace period for stop_instance

components:
  - type: model
    task: text-to-video
    driver: custom
    family: minimax-h3
    model: MiniMaxAI/MiniMax-H3
    runtime:
      type: process                   # or: virtualenv (per-component venv on the instance)
      remote: gpu-h100
```

### 16.7.4 Field Reference

| Field | Type | Default | Description |
|---|---|---|---|
| `api_key` | string | — | **Required.** Vast.ai API key. |
| `gpu_type` | string | — | **Required.** Vast GPU catalog name. |
| `gpu_count` | int | `1` | Number of GPUs attached to the instance. |
| `cloud_type` | enum | `VERIFIED` | `DATACENTER` (strictly commercial DC) \| `VERIFIED` (Vast-vetted hosts, DC or non-DC) \| `UNVERIFIED` (peer-hosted only) \| `ALL`. |
| `max_price` | float | `null` | Hourly price ceiling in USD; offers above this are filtered out. |
| `image` | string | `pytorch/pytorch:2.4.0-cuda12.4-cudnn9-runtime` | Instance container image. |
| `network_volume_id` | int | `null` | Vast.ai network volume ID to link. Integer only — Vast prints volumes as `V.<int>`; pass just the integer part. |
| `volume_mount_path` | string | `/workspace` | Mount path for the network volume inside the container. |
| `container_disk_gb` | int | `20` | Ephemeral root disk size. |
| `worker_port` | int | `8000` | Container port Vast will host-port-map to the public IP. |
| `environment` | map | `null` | Extra env vars for the instance container. |
| `idle_timeout` | duration | `15m` | Instance stop delay after the last request. `0s` disables auto-stop. |
| `start_timeout` | duration | `30m` | Max time for instance boot + image pull + WS attach before failure. |
| `stop_timeout` | duration | `2m` | Graceful stop deadline. |

### 16.7.5 Lifecycle and Billing Safeguards

Vast.ai instances follow the standard `setup / start / stop / teardown`
lifecycle, aligned with `docker-compose up / create / start / stop / down`:

- **`setup` (at `model-compose up`).** Reclaims orphan instances from
  previous sessions, creates a fresh instance, waits for it to reach
  `running`, and persists `(instance_id, auth_token)` so the next
  session can claim it without paying the create cost again.
- **`start`.** Resumes the `stopped` instance to `running` (seconds)
  and attaches the WS transport. The network volume stays linked so
  model weights are already warm.
- **`stop`.** Detaches the transport and `stop_instance`s. The
  instance stays provisioned on the account so the next `start` is
  another cheap resume.
- **`teardown` (at `model-compose down`).** `destroy_instance` — the
  instance is gone after this returns. The network volume is **not
  deleted**; manage it yourself from the dashboard or
  `vastai delete volume <id>`.

Vast instances are billed by the second, so additional guardrails
prevent runaway cost:

- **Attach probe before upload.** On every `start`, model-compose
  probes the WS port with a short timeout first — if a previous
  session's worker is still serving, it skips the full upload + pip
  install path and attaches directly.
- **Attach-failure stop.** If the WS handshake fails after bootstrap
  (slow image pull exceeded `start_timeout`, bootstrap crashed), the
  instance is `stop`ped — not destroyed — because transient failures
  are common and a resumed instance can usually recover. Destruction
  is reserved for `teardown`.
- **Resume-failure recovery.** If `start_instance` fails permanently
  (e.g. the host reclaimed the GPU while the instance was stopped),
  the dead instance is destroyed and a fresh one is provisioned.
  Weights on the network volume are reused.
- **Shared-secret auth.** The host port Vast exposes is reachable from
  the public internet the moment the instance is `running`. Every
  session uses a fresh random bearer token injected into the
  instance's env; connections without the correct
  `Authorization: Bearer <token>` header are rejected at the WS
  upgrade.

### 16.7.6 Network Volumes

Vast network volumes carry two benefits over the instance's ephemeral
disk:

1. **Model persistence.** Weights downloaded by HuggingFace cache
   survive `stop_instance` and `destroy_instance`, so re-launch is
   seconds instead of minutes.
2. **pip cache.** The bootstrap script caches wheels at
   `/workspace/.pip-cache`, so re-installing model-compose on a resumed
   instance skips the slow dependency build.

Vast volumes are **not creatable from the dashboard today** — the Vast
Storage page lists existing volumes but has no "Create Network Volume"
form. Use the CLI:

```bash
# 1) Search for volume offers on hosts you want to pin to
vastai search volumes "verified=true disk_space>=20" -o storage_cost

# 2) Create a 20 GB volume on the chosen host (offer ID from step 1)
vastai create volume <OFFER_ID> -s 20 -n mindor_whisper_vol

# 3) Confirm the volume's integer ID (Vast prints it as V.<int>)
vastai show volumes

# 4) Reference the integer part in your compose config
```

```yaml
machines:
  - id: gpu-4090
    type: vastai
    # ...
    network_volume_id: 58912451
    volume_mount_path: /workspace
```

Note:

- **Volume names must be alphanumeric or underscores** (max 64 chars).
  Hyphens are rejected.
- Vast volumes are **machine-local** — any instance that links the
  volume is pinned to that machine. The runtime automatically adds a
  `machine_id=<host>` filter to the offer search when
  `network_volume_id` is set.
- The volume survives instance stop/resume/destroy. Delete it
  explicitly with `vastai delete volume <id>` when done.

### 16.7.7 When Vast.ai Doesn't Fit

Vast.ai trades price for operational surface area. Prefer RunPod or a
local runtime when:

- You need a built-in HTTPS proxy per instance — Vast exposes
  containers over raw host ports (currently `ws://`, auth-token
  secured). RunPod's `*.proxy.runpod.net` is `wss://` out of the box.
- You cannot create a Vast network volume (the dashboard flow is not
  shipped yet) and your model weights are large enough that
  destroy-and-redownload is prohibitive — RunPod's volumes are
  dashboard-managed and datacenter-wide.
- You need strict SLA guarantees — Vast's reliability is
  host-dependent; the `VERIFIED` tier narrows it to Vast-vetted hosts
  but still varies by machine.

---

## 16.8 Generic Machines (SSH)

A user-provided host reached over SSH is modeled as a **generic machine**
under the top-level `machines:` block — a peer to `runpod` / `vastai` —
and components target it via `runtime.remote: <machine-id>`. The
controller stays on your local machine; the worker — and, for
`virtualenv`, its venv on disk — lives on the remote host, with IPC
flowing through an SSH exec channel. Multiple components can share one
generic machine; the SSH connection is opened once and refcounted across
components.

This is lighter than RunPod (no pod provisioning, no HTTPS proxy) and
heavier than `embedded` (SSH connect + remote Python cold start). Use it
to burst onto a shared workstation or lab machine that you already keep
reachable over SSH.

### 16.8.1 How It Works

When `model-compose up` first touches a component whose `runtime.remote`
points at a generic machine, model-compose:

1. Opens an SSH connection via `paramiko` to the machine's `host` as
   `user`, authenticating with the configured `key` or `password`.
2. Probes the remote shell (`platform.system()`) and resolves the
   system Python's `sys.executable` under an interactive login so
   pyenv / conda / activated venv setup in `.bashrc` is honored.
3. If the remote cache is stale (version sentinel at
   `{working_dir}/.mindor-src/.version` missing or mismatched):
   uploads the host-side mindor source to `{working_dir}/.mindor-src/`
   via tar-over-exec, then installs bootstrap requirements into
   `{working_dir}/.site-packages/` with `uv pip` (fallback: venv `pip`).
   The cache is shared across all workers on the host.
4. For each component that opens a channel, runs an SSH exec session
   with `python -m mindor.core.component.runtime.machine.worker` under
   the resolved interpreter, carrying `MINDOR_SRC_DIR`,
   `MINDOR_VENV_DIR`, and `PYTHONPATH` in the env. The exec channel's
   stdin/stdout carry the framed IPC stream; stderr is forwarded to the
   host's stderr prefixed with the worker id.
5. If the component's runtime is `virtualenv`, the remote worker peeks
   at the START message, provisions a per-component venv at
   `{working_dir}/.venvs/{venv_label}/`, and re-execs into that venv's
   Python. `process` runtimes run under the resolved system Python
   directly.

Subsequent requests flow through the same SSH exec channel. On
`model-compose down` each component's channel is closed and the shared
transport eventually closes when refcount reaches zero; the on-disk
`.mindor-src/`, `.site-packages/`, and `.venvs/` survive for the next `up`.

### 16.8.2 Process Runtime (Remote)

```yaml
machines:
  - id: lab-box
    type: generic
    host: ${env.REMOTE_HOST}
    user: ${env.REMOTE_USER}
    key: ${env.REMOTE_SSH_KEY}
    working_dir: ${env.REMOTE_WORKING_DIR}

components:
  - type: shell
    runtime:
      type: process
      remote: lab-box
    action:
      command: [ "uname", "-a" ]
```

Prerequisites on the remote host:

- SSH access via key or password authentication.
- A Python interpreter reachable from the user's interactive shell —
  the host uploads the mindor source and bootstrap requirements, so
  the remote does not need `mindor` pre-installed. `sys.executable`
  is resolved on connect (pyenv / conda / activated venv all work).
- A supported login shell — **bash / zsh** (POSIX) or **PowerShell** on
  Windows. The remote shell is probed via `platform.system()`, and the
  command dialect is chosen automatically. On Windows targets the remote
  OpenSSH service's default shell must be set to `powershell.exe` or
  `pwsh.exe`; `cmd.exe` is not supported (see below for the registry
  setting).

No daemons, no containers, no volume mounts. See the
[`remote-process/`](../../examples/runtime/remote-process) example for a
runnable end-to-end wiring.

### 16.8.3 VirtualEnv Runtime (Remote)

```yaml
machines:
  - id: lab-box
    type: generic
    host: ${env.REMOTE_HOST}
    user: ${env.REMOTE_USER}
    key: ${env.REMOTE_SSH_KEY}
    working_dir: ${env.REMOTE_WORKING_DIR}

components:
  - type: shell
    runtime:
      type: virtualenv
      remote: lab-box
    action:
      command: [ "sh", "-c", "python -c 'import sys; print(sys.executable)'" ]
```

In addition to the Process prerequisites:

- `python -m venv` must work on the remote user's resolved interpreter
  (standard library — no extra install).
- Optional: `uv` on `$PATH` makes venv provisioning faster and shares
  wheel bytes across venvs on the same filesystem. The runtime falls
  back to the venv's `pip` when `uv` is not found.

The per-component venv is provisioned lazily inside the worker — the
first `up` for each distinct `venv_label` creates the venv and installs
its requirements; subsequent runs with the same label reuse it in
seconds. The venv's `mindor.pth` points at `{working_dir}/.mindor-src/`,
so the uploaded source is shared across every venv on the host. See
[`remote-virtualenv/`](../../examples/runtime/remote-virtualenv) for the
full example.

**Supported remote shells:**

- **POSIX (bash / zsh)** — default on Linux and macOS targets.
- **PowerShell on Windows** — the remote OpenSSH service's default shell
  must be set to `powershell.exe` or `pwsh.exe`. The out-of-the-box
  Windows default is `cmd.exe`, which this runtime does not target.
  Change it with:
  ```powershell
  New-ItemProperty -Path "HKLM:\SOFTWARE\OpenSSH" -Name DefaultShell `
    -Value "C:\Program Files\PowerShell\7\pwsh.exe" -PropertyType String -Force
  ```
  The runtime probes `platform.system()` on the remote python during
  machine start and picks the right command dialect automatically.
- **pyenv driver** — uses `pyenv` on POSIX and `pyenv-win` on Windows;
  both expose the same `pyenv versions --bare` / `pyenv root` CLI, so
  the Windows binary layout (`{root}\versions\{v}\python.exe`) is
  handled by the runtime.

### 16.8.4 Machine Field Reference

The `generic` machine config fields:

| Field | Required | Description |
|-------|----------|-------------|
| `id` | yes (top-level) | Machine identifier referenced by `runtime.remote: <id>`. |
| `type` | yes | Must be `generic`. |
| `host` | yes | Remote host name or IP |
| `user` | optional | Login user; falls back to SSH client defaults |
| `port` | optional | SSH port (default `22`) |
| `key` | — | Path to the private key; takes precedence over `password` |
| `key_passphrase` | optional | Passphrase if the key is encrypted |
| `password` | — | Password-based auth; use only when key auth is impractical |
| `strict_host_key` | optional | Verify host key against `known_hosts` (default `true`) |
| `known_hosts` | optional | Path to `known_hosts`; defaults to `~/.ssh/known_hosts` |
| `working_dir` | optional | Base directory on the remote host used for `.mindor-src/`, `.site-packages/`, and `.venvs/` caches |
| `keepalive_interval` | optional | SSH-level TCP keepalive (default `30s`; `0s` disables) |
| `start_timeout` | optional | Maximum time to wait for the SSH connect + source upload + bootstrap install (default `10m`) |
| `environment` | optional | Extra env vars set on every worker subprocess spawned over SSH exec |
| `worker_port` | optional | Unused for generic (SSH has no listening dispatcher); kept for cross-machine consistency |

Exactly one of `key` or `password` is required; SSH agent / default-key
fallback is not supported yet.

### 16.8.5 When Generic Machines Don't Fit

Prefer other machine types or runtimes when:

- The remote host is a cloud GPU you provision per request — use a
  `runpod` or `vastai` machine, which handles the pod lifecycle.
- The workload needs a specific container image — use `docker` /
  `apple-container` (local only for now).
- The host doesn't give you SSH or disk write access under `working_dir`
  — the source upload + bootstrap install path requires both.
- The round-trip latency across SSH is unacceptable for the component's
  response-time budget — SSH connect + remote Python cold start adds
  seconds to the first request.

---

## 16.9 Deployment Best Practices

### Environment-specific Deployment Strategies

**Local development environment:**
- Native runtime for rapid iteration
- Manage environment variables with `.env` file
- Use console logger (`level: debug`)

**Staging/testing environment:**
- Docker runtime to mimic production
- File logger for log retention
- Validate resource limits and health checks

**Production environment:**
- Docker runtime required
- `restart: unless-stopped` for auto-recovery
- Apply resource limits (`mem_limit`, `cpus`)
- Configure health checks and monitoring
- Ensure data persistence with volumes
- Manage secrets via environment variables
- Integrate with log aggregation system
- Configure concurrency control

### Performance Optimization

1. **Concurrency tuning**: Configure `max_concurrent_count` for workload
2. **Resource allocation**: Monitor CPU/memory usage and set appropriate limits
3. **Log level**: Use `info` or higher in production (exclude debug logs)
4. **Log rotation**: Control disk usage with Docker logging options
5. **Volume mounts**: Consider tmpfs for performance-critical data

### Security Hardening

1. **Least privilege principle**: Run containers as non-root user
2. **Secret separation**: Use environment variables, never commit secrets to repository
3. **Network isolation**: Use dedicated networks when needed
4. **Regular updates**: Regularly update base images and dependencies
5. **Security scanning**: Use vulnerability scanning tools during image builds

### Reliability Improvements

1. **Health checks**: Always configure health checks
2. **Restart policy**: Use `always` or `unless-stopped` in production
3. **Graceful shutdown**: Ensure proper termination via signal handling
4. **Backups**: Regular backups for critical data
5. **Monitoring**: Set up real-time metrics and alerts

---

## Next Steps

Try it out:
- Deploy controller to production environment
- Multi-container configuration with Docker Compose
- Kubernetes cluster deployment
- CI/CD pipeline integration
- Build monitoring dashboards

---

**Next Chapter**: [17. Practical Examples](./17-practical-examples.md)
