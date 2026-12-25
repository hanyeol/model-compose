# Component Configuration Reference

Components are reusable service definitions that perform specific tasks within workflows. They encapsulate functionality such as HTTP requests, AI model inference, data processing, and external service integration.

## Basic Structure

### Single Component

```yaml
component:
  type: agent | http-client | http-server | websocket-client | websocket-server | mcp-server | mcp-client | model | agent-memory | agent-todo | model-tokenizer | model-trainer | datasets | vector-processor | vector-store | graph-store | search-engine | key-value-store | file-store | workflow | shell | text-splitter | text-parser | text-processor | text-converter | text-renderer | document-loader | image-loader | image-processor | image-drawing | image-compressor | image-analyzer | video-scene-detector | video-converter | video-encoder | video-frame-extractor | html-frame-renderer | video-clipper | video-mixer | video-analyzer | audio-extractor | audio-converter | audio-feature-extractor | audio-analyzer | music-segment-detector | music-analyzer | music-synthesizer | music-renderer | music-pitch-corrector | music-score-loader | music-score-renderer | audio-silence-detector | audio-synchronizer | audio-clipper | audio-mixer | model-3d-loader | model-3d-converter | model-3d-analyzer | model-3d-assembler | camera-pose-estimator | media-inspector | media-downloader | subtitle-loader | web-scraper | web-browser | screen-capture | rtmp-publisher
  id: component-id
  runtime: native | embedded | process | virtualenv | docker | apple-container  # default: native
  max_concurrent_count: 0
  default: false
  # ... type-specific configuration
```

### Multiple Components

```yaml
components:
  - id: api-client
    type: http-client
    base_url: https://api.example.com
    
  - id: local-model
    type: model
    model: microsoft/DialoGPT-medium
    
  - id: data-processor
    type: shell
    command: python process.py
```

## Component Types

Model-compose supports the following component types:

| Type | Description | Documentation |
|------|-------------|---------------|
| `agent` | Autonomous AI agent with tool use | [agent.md](components/agent.md) |
| `http-client` | HTTP client for making API requests | [http-client.md](components/http-client.md) |
| `http-server` | HTTP server for hosting services | [http-server.md](components/http-server.md) |
| `websocket-client` | WebSocket client for real-time connections | [websocket-client.md](components/websocket-client.md) |
| `websocket-server` | WebSocket server for real-time services | [websocket-server.md](components/websocket-server.md) |
| `mcp-server` | MCP server for protocol support | [mcp-server.md](components/mcp-server.md) |
| `mcp-client` | MCP (Model Context Protocol) client | [mcp-client.md](components/mcp-client.md) |
| `model` | AI model inference (local/remote) | [model.md](components/model.md) |
| `agent-memory` | Session-based conversation memory | [agent-memory.md](components/agent-memory.md) |
| `agent-todo` | Session-scoped todo list for LLM scratchpads | [agent-todo.md](components/agent-todo.md) |
| `model-tokenizer` | Model tokenization (encode, decode, count) | [model-tokenizer.md](components/model-tokenizer.md) |
| `model-trainer` | Model fine-tuning (SFT, classification, LoRA) | [model-trainer.md](components/model-trainer.md) |
| `datasets` | Dataset loading and transformation | [datasets.md](components/datasets.md) |
| `vector-processor` | Vector math operations (similarity, distance, top-k, normalization, aggregation) | [vector-processor.md](components/vector-processor.md) |
| `vector-store` | Vector database operations | [vector-store.md](components/vector-store.md) |
| `graph-store` | Graph database operations | [graph-store.md](components/graph-store.md) |
| `search-engine` | Full-text search engine (SQLite FTS5) | [search-engine.md](components/search-engine.md) |
| `key-value-store` | Key-value data storage | [key-value-store.md](components/key-value-store.md) |
| `file-store` | File/object storage (local, AWS S3, GCP Storage, Azure Blob, SFTP) | [file-store.md](components/file-store.md) |
| `workflow` | Sub-workflow execution | [workflow.md](components/workflow.md) |
| `shell` | Shell command execution | [shell.md](components/shell.md) |
| `text-splitter` | Text processing and splitting | [text-splitter.md](components/text-splitter.md) |
| `text-parser` | Extract structured data (JSON/YAML/XML/table/list/regex) from noisy free-form text | [text-parser.md](components/text-parser.md) |
| `text-processor` | In-place text transforms: strip HTML/markdown, normalize whitespace/unicode, truncate to length, regex replace, concat | [text-processor.md](components/text-processor.md) |
| `text-converter` | Structure-preserving format conversion (HTML → Markdown via markdownify) | [text-converter.md](components/text-converter.md) |
| `text-renderer` | Render a template string into text — for assembling prompts and other outputs | [text-renderer.md](components/text-renderer.md) |
| `document-loader` | Parse PDF/DOCX/HTML/etc. into a streaming sequence of chunk records (docling, pypdf) | [document-loader.md](components/document-loader.md) |
| `image-loader` | Load image files (png/jpeg/webp/bmp/gif/tiff/ico) into the pipeline as an `ImageStreamResource` via Pillow | [image-loader.md](components/image-loader.md) |
| `image-processor` | Image transformation and processing | [image-processor.md](components/image-processor.md) |
| `image-drawing` | Draw shapes, text, and bitmaps onto images (Pillow ImageDraw) | [image-drawing.md](components/image-drawing.md) |
| `image-compressor` | PNG compression (Pillow, oxipng, pngquant) | [image-compressor.md](components/image-compressor.md) |
| `image-analyzer` | Measure brightness, contrast, sharpness (blur), and exposure clipping via Pillow + numpy | [image-analyzer.md](components/image-analyzer.md) |
| `video-scene-detector` | Video scene change detection | [video-scene-detector.md](components/video-scene-detector.md) |
| `video-converter` | Video format/codec conversion | [video-converter.md](components/video-converter.md) |
| `video-encoder` | Encode PIL frames into video, or re-encode existing video, with optional audio track (ffmpeg) | [video-encoder.md](components/video-encoder.md) |
| `video-frame-extractor` | Decode video and extract frames as images | [video-frame-extractor.md](components/video-frame-extractor.md) |
| `html-frame-renderer` | Drive an HTML animation via `window.render(t)` and capture each frame as a PIL image (Playwright) | [html-frame-renderer.md](components/html-frame-renderer.md) |
| `video-clipper` | Clip one or more time ranges out of a video (ffmpeg stream copy) | [video-clipper.md](components/video-clipper.md) |
| `video-mixer` | Composite multiple videos into one — concat (join end-to-end) or overlay (watermark, picture-in-picture) via ffmpeg | [video-mixer.md](components/video-mixer.md) |
| `video-analyzer` | Measure black frames, freezes, brightness, and motion via ffmpeg filters | [video-analyzer.md](components/video-analyzer.md) |
| `audio-extractor` | Extract audio streams from media | [audio-extractor.md](components/audio-extractor.md) |
| `audio-converter` | Audio format/codec conversion | [audio-converter.md](components/audio-converter.md) |
| `audio-feature-extractor` | Per-frame audio features for visualization (spectrum, waveform) | [audio-feature-extractor.md](components/audio-feature-extractor.md) |
| `audio-analyzer` | Measure loudness (LUFS), peak, gain, clipping, and silence via ffmpeg filters | [audio-analyzer.md](components/audio-analyzer.md) |
| `music-segment-detector` | Detect structural segment boundaries in music (intro/verse/chorus) via chroma-CQT and Laplacian or agglomerative segmentation | [music-segment-detector.md](components/music-segment-detector.md) |
| `music-analyzer` | Analyze music properties: beats/BPM, onsets, tempogram, active regions, key/chroma/tonnetz, spectral brightness/flatness, and harmonic-vs-percussive ratio via librosa | [music-analyzer.md](components/music-analyzer.md) |
| `music-synthesizer` | Synthesize a stereo WAV from a beat-timeline score — instrument voices (kick, snare, hat, chord, whoosh, ...) placed on beats, with kick-driven sidechain ducking and a soft-clip/normalize/fade master chain | [music-synthesizer.md](components/music-synthesizer.md) |
| `music-renderer` | Render a MIDI file to raw PCM audio through a sampled SFZ instrument (sfizz via pysfizz); lazy-loads SFZ banks per declared instrument and caches them by `(id, sample_rate)` | [music-renderer.md](components/music-renderer.md) |
| `music-pitch-corrector` | Correct vocal pitch offline: snap each sung note to a scale (or follow a reference melody) and resynthesize via WORLD vocoder while preserving timbre | [music-pitch-corrector.md](components/music-pitch-corrector.md) |
| `music-score-loader` | Load symbolic music scores (MIDI, MusicXML) and emit a `MusicScore` — parts (notes/lyrics/clefs) plus score-level tempos, time/key signatures, and harmonies | [music-score-loader.md](components/music-score-loader.md) |
| `music-score-renderer` | Render MusicXML scores into per-page SVG, PDF, or PNG via Verovio (SVG native; PDF via svglib + reportlab; PNG via resvg-py) | [music-score-renderer.md](components/music-score-renderer.md) |
| `audio-silence-detector` | Detect silent regions in audio via ffmpeg's `silencedetect` filter | [audio-silence-detector.md](components/audio-silence-detector.md) |
| `audio-synchronizer` | Compute time offsets between multiple recordings that share the same audio via FFT cross-correlation | [audio-synchronizer.md](components/audio-synchronizer.md) |
| `audio-clipper` | Clip one or more time ranges out of an audio file (ffmpeg stream copy) | [audio-clipper.md](components/audio-clipper.md) |
| `audio-mixer` | Combine multiple audios into one — concat (join end-to-end) or overlay (layer with per-overlay timing, gain, pan, fade) via ffmpeg | [audio-mixer.md](components/audio-mixer.md) |
| `model-3d-loader` | Load 3D model files (glb/gltf/obj/ply/stl/fbx/.blend) into the pipeline as a `Model3DStreamResource` via trimesh (native) or headless Blender | [model-3d-loader.md](components/model-3d-loader.md) |
| `model-3d-converter` | Convert 3D model files between formats (glb/gltf/obj/stl/ply/dae/off/3mf) via trimesh | [model-3d-converter.md](components/model-3d-converter.md) |
| `model-3d-analyzer` | Measure geometric, topological, and physical properties of a 3D model — mass center, bounds, volume, surface area, topology, components, convex hull, OBB, inertia, mesh quality, holes, principal axes, curvature, point density, color stats — and inspect assembled models: engagements, interference, degrees of freedom, statics, joint strength — via trimesh | [model-3d-analyzer.md](components/model-3d-analyzer.md) |
| `model-3d-assembler` | Build an assembly from catalog parts by mating their ports (parts catalog and connection rules given as data) and write it as a glTF scene that carries the assembly graph | [model-3d-assembler.md](components/model-3d-assembler.md) |
| `camera-pose-estimator` | Recover per-image camera poses and a sparse 3D point cloud from overlapping photos via COLMAP Structure-from-Motion (pycolmap) | [camera-pose-estimator.md](components/camera-pose-estimator.md) |
| `media-inspector` | Read audio/video/image metadata (format, streams, EXIF) via ffprobe or exiftool | [media-inspector.md](components/media-inspector.md) |
| `media-downloader` | Download audio or video from a URL (YouTube, Vimeo, etc.) via yt-dlp | [media-downloader.md](components/media-downloader.md) |
| `subtitle-loader` | Load subtitles from a URL (yt-dlp) or parse a local file / upload / raw text into segments | [subtitle-loader.md](components/subtitle-loader.md) |
| `web-scraper` | Web page scraping with CSS/XPath | [web-scraper.md](components/web-scraper.md) |
| `web-browser` | Browser automation via Chrome DevTools Protocol | [web-browser.md](components/web-browser.md) |
| `screen-capture` | Live screen, region, or window capture with system/microphone audio as continuous streams | [screen-capture.md](components/screen-capture.md) |
| `rtmp-publisher` | Publish video, frames, or audio to RTMP endpoints (YouTube Live, Twitch, Facebook Live, etc.) via ffmpeg | [rtmp-publisher.md](components/rtmp-publisher.md) |

## Common Configuration Properties

All components inherit these common properties from `CommonComponentConfig`:

### Core Properties

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `id` | string | `__component__` | Unique identifier for the component |
| `type` | string | **required** | Component type (see table above) |
| `runtime` | string | `native` | Runtime environment: `native`, `embedded`, `process`, `virtualenv`, `docker`, or `apple-container` |
| `max_concurrent_count` | integer | `0` | Maximum concurrent actions this component can handle (`0` = unlimited) |
| `default` | boolean | `false` | Whether to use this component when none is explicitly specified |

### Actions

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `action` | object | - | Single action definition for the component (shorthand for single-action components) |
| `actions` | array | `[]` | List of actions available within this component (for multi-action components) |

Components can define a single action using `action:` (singular) or multiple actions using `actions:` (plural). This is consistent with the `component:` / `components:` pattern used elsewhere.

## Component Usage Patterns

### Single Action Component

For simple components with one primary action, wrap the action-specific fields under `action:`:

```yaml
component:
  type: http-client
  base_url: https://api.openai.com/v1
  action:
    path: /chat/completions
    method: POST
    headers:
      Authorization: Bearer ${env.OPENAI_API_KEY}
    body:
      model: gpt-4o
      messages:
        - role: user
          content: ${input.prompt}
```

### Multi-Action Component

For components supporting multiple operations:

```yaml
component:
  type: http-client
  base_url: https://api.slack.com
  actions:
    - id: send-message
      path: /chat.postMessage
      method: POST
      body:
        channel: ${input.channel}
        text: ${input.text}
        
    - id: list-channels
      path: /conversations.list
      method: GET
      params:
        limit: 200
```

### Default Component

Mark a component as default to use it when no specific component is referenced:

```yaml
components:
  - id: primary-model
    type: model
    model: gpt-4o
    default: true
    
  - id: backup-model
    type: model
    model: gpt-3.5-turbo
```

## Runtime Configuration

Components can run in different runtime environments. The runtime determines where and how the component executes.

### Embedded Runtime (Default)

The default runtime that executes components in the current process.

```yaml
component:
  type: model
  runtime: embedded  # or omit this line (embedded is default)
  model: microsoft/DialoGPT-medium
```

**Characteristics:**
- Runs in the same process as the controller
- Fastest startup time and lowest overhead
- Shares memory space with the main application
- Best for lightweight tasks and quick operations

**Use Cases:**
- Simple API calls and HTTP requests
- Lightweight data transformations
- Quick model inference with small models
- Components that need fast response times

### Process Runtime

Runs components in separate Python processes for process isolation while maintaining faster startup than Docker.

```yaml
component:
  type: model
  runtime: process
  model: meta-llama/Llama-3.1-70B
```

**Characteristics:**
- Runs in a separate Python process
- Process-level memory and resource isolation
- Faster startup than Docker, slower than embedded
- Independent crash handling (one component crash won't affect others)

**Use Cases:**
- Heavy models that could consume significant memory
- Multiple GPU utilization (separate processes for each GPU)
- Blocking operations that shouldn't block the main event loop
- Components that need isolation but don't require containers

**Advanced Configuration:**

```yaml
component:
  type: model
  runtime:
    type: process
    env:
      CUDA_VISIBLE_DEVICES: "0"
      PYTORCH_CUDA_ALLOC_CONF: "max_split_size_mb:512"
    start_timeout: 120
    stop_timeout: 30
  model: stabilityai/stable-diffusion-xl-base-1.0
```

### Virtualenv Runtime

Runs components inside an isolated Python virtual environment, giving each component its own dependency stack without containerization.

```yaml
component:
  type: shell
  runtime: virtualenv
  command: [python, train.py]
```

**Characteristics:**
- Creates a per-component venv at `.runtime/components/<id>/venv` (configurable)
- Injects the host's `mindor` source and installs `requirements.txt` into the venv
- Reinjection is skipped automatically when the host `mindor` version is unchanged
- Worker runs on the venv's Python interpreter and communicates with the parent over a pipe-based JSON channel

**Use Cases:**
- Components that need a specific Python version (via `pyenv`)
- Components with conflicting Python package requirements
- Lighter-weight isolation than Docker, with dependency separation

**Advanced Configuration:**

```yaml
component:
  type: shell
  runtime:
    type: virtualenv
    driver: pyenv          # 'python' (current interpreter) or 'pyenv' (specific version)
    python: "3.12.0"       # required when driver is 'pyenv'
    path: .venv/training   # custom venv directory (default: .runtime/components/<id>/venv)
    env:
      CUDA_VISIBLE_DEVICES: "0"
    start_timeout: 300s
    stop_timeout: 30s
  command: [python, train.py]
```

**Fields:**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `driver` | string | `python` | `python` uses the current interpreter; `pyenv` uses a pyenv-managed version |
| `python` | string | - | Python version (pyenv driver only, e.g. `3.12.0`) |
| `path` | string | - | Virtualenv directory (relative to CWD); defaults to `.runtime/components/<id>/venv` |
| `env` | object | `{}` | Environment variables for the worker subprocess |
| `start_timeout` | string \| number | `60s` | Worker start timeout |
| `stop_timeout` | string \| number | `30s` | Worker stop timeout |

The venv directory contains a `mindor/.version` marker recording the injected mindor version; matching versions skip reinjection on subsequent starts. To force a clean reinstall, delete the venv directory.

### Docker Runtime

Runs components in isolated Docker containers for enhanced security and reproducibility.

```yaml
component:
  type: model
  runtime: docker
  model: meta-llama/Llama-3.1-70B
```

**Characteristics:**
- Complete process and resource isolation
- Reproducible environment across deployments
- Better security through containerization
- Higher startup overhead

**Use Cases:**
- Production deployments requiring isolation
- Large models that need resource limits
- Components with specific dependency requirements
- Multi-tenant scenarios requiring security

### RunPod Machine

Runs the component on a remote [RunPod](https://www.runpod.io/) GPU pod and
tunnels IPC through the pod's HTTPS proxy. Declare the pod once under the
top-level `machines:` block and reference it from the component's
`runtime.remote` field. The pod is provisioned at `model-compose up` and
stopped after `idle_timeout` so GPU billing is paused between request bursts;
the next request transparently resumes it. See
[User Guide 16.6](../../user-guide/16-deployment.md#166-runpod-runtime) for the
full configuration reference.

```yaml
machine:
  id: minimax-pod
  type: runpod
  api_key: ${env.RUNPOD_API_KEY}
  gpu_type: NVIDIA H100 PCIe
  gpu_count: 4
  network_volume_id: vol_abc123
  idle_timeout: 15m

component:
  type: model
  task: text-to-video
  driver: custom
  family: minimax-h3
  model: MiniMaxAI/MiniMax-H3
  runtime:
    type: process
    remote: minimax-pod
```

**Characteristics:**
- Burst access to multi-GPU hardware without a local machine
- Model weights persist on a network volume across pod stop/resume
- `up` provisions the pod (~30-120s); subsequent idle/resume cycles are
  seconds, not minutes
- Billing stops automatically after `idle_timeout`

**Use Cases:**
- Large models (70B+, video generation) that exceed local VRAM
- Occasional heavy inference that doesn't justify a dedicated GPU host
- Development against production-class GPUs (H100, H200)

### Vast.ai Machine

Runs the component on a remote [Vast.ai](https://vast.ai/) GPU instance and
tunnels IPC through the instance's Vast-mapped host port. Declare the
instance once under the top-level `machines:` block and reference it from the
component's `runtime.remote` field. Same lifecycle shape as `runpod`, but on
Vast's peer/datacenter marketplace — typically cheaper for the same GPU and
reaches down to consumer cards (4090/5090) that RunPod does not list. See
[User Guide 16.7](../../user-guide/16-deployment.md#167-vastai-runtime) for
the full configuration reference.

```yaml
machine:
  id: whisper-instance
  type: vastai
  api_key: ${env.VASTAI_API_KEY}
  gpu_type: RTX 4090
  cloud_type: VERIFIED
  network_volume_id: 58912451
  idle_timeout: 15m

component:
  type: model
  task: speech-to-text
  driver: huggingface
  architecture: whisper
  model: openai/whisper-large-v3-turbo
  runtime:
    type: process
    remote: whisper-instance
```

**Characteristics:**
- Peer/datacenter marketplace with ~30–50% price advantage vs. RunPod
  on the same GPU, plus consumer-GPU inventory
- Model weights persist on a machine-local network volume across
  instance stop/resume; the runtime pins the offer search to the
  volume's host automatically
- `up` provisions the instance (~30–120s, plus any image pull on cold
  hosts); subsequent idle/resume cycles are seconds, not minutes
- Billing stops automatically after `idle_timeout`

**Use Cases:**
- Cost-sensitive deployments where RunPod's premium is hard to justify
- Workloads that fit on consumer cards (4090, 5090) not available on
  RunPod
- Burst to H100 / H200 inventory without a RunPod commitment

### Remote Execution (SSH)

`process` and `virtualenv` runtimes accept a `remote` block that moves the
worker onto an SSH-reachable host. The controller still runs on your local
machine; the worker process (and, for `virtualenv`, the venv on disk) lives
on the remote side, with IPC flowing through an SSH exec channel.

```yaml
component:
  type: shell
  runtime:
    type: virtualenv            # or `process`
    remote:
      type: generic
      host: gpu-box.example.com
      user: hanyeol
      key: ~/.ssh/id_ed25519
      working_dir: /home/hanyeol/Projects/model-compose
```

The `remote` field is either a string referring to a machine declared under
the top-level `machines:` block, or an inline `MachineConfig` as shown above.
Transport-level settings such as `keepalive_interval` and `start_timeout` live
on the machine config itself; this component-side field is just the pointer.

**Characteristics:**
- The controller connects via `paramiko`; `strict_host_key` and
  `known_hosts` behave like OpenSSH.
- `working_dir` is both the remote `cwd` for the worker and the anchor
  for machine-side caches (`.mindor-src/`, `.site-packages/`, `.venvs/`).
- The host-side mindor source is uploaded to `{working_dir}/.mindor-src/`
  on first `up`; bootstrap requirements install into
  `{working_dir}/.site-packages/` and are shared across all workers on
  the host.
- `process + remote` runs the worker under the remote system Python,
  resolved on connect (pyenv / conda / activated venv all work).
- `virtualenv + remote` goes further: when the worker boots on the
  remote, it creates a per-component venv under
  `{working_dir}/.venvs/{venv_label}/`, writes a `mindor.pth` pointing at
  `{working_dir}/.mindor-src/`, and re-execs into the venv's Python.
  Two components with the same `venv_label` share the same venv.

**Use Cases:**
- Burst to a shared GPU workstation without baking a Docker image
- Keep the controller close to users while the heavy worker lives on a
  colo / lab machine
- Share a long-lived venv across many model-compose projects on the
  remote host

See the [`remote-process/`](../../../examples/runtime/remote-process) and
[`remote-virtualenv/`](../../../examples/runtime/remote-virtualenv)
examples for end-to-end wiring.

### Choosing a Runtime

Runtime is the **isolation** axis (how the worker runs); the optional
`remote` field pins it to a **machine** (where it runs). Any `process` or
`virtualenv` runtime can target a local machine (no `remote`), an SSH-reachable
host (`remote: <generic-machine>`), or a cloud GPU (`remote: <runpod-machine>`
or `<vastai-machine>`).

| Runtime | Startup Speed | Isolation | Overhead | Best For |
|---------|--------------|-----------|----------|----------|
| **embedded** | Fast | None | Minimal | Default choice, lightweight tasks |
| **process** | Medium | Process | Medium | Heavy models, GPU isolation, crash isolation |
| **virtualenv** | Medium (slow first run) | Process + dependencies | Medium | Per-component Python versions or conflicting packages |
| **docker** | Slow | High | High | Production, security-critical workloads |

Combined with a remote machine, `process`/`virtualenv` give you remote
execution without baking an image:
- `remote: <generic-machine>` — SSH-reachable workstation or lab host.
- `remote: <runpod-machine>` — on-demand RunPod GPU pod.
- `remote: <vastai-machine>` — on-demand Vast.ai GPU instance.

## Concurrency Control

Control how many actions can run simultaneously:

```yaml
component:
  type: http-client
  max_concurrent_count: 5
  base_url: https://api.example.com
```

This allows up to 5 concurrent HTTP requests from this component.

## Component Lifecycle

Components follow this lifecycle:

1. **Initialization**: Component is created and configured
2. **Setup**: Runtime environment is prepared (Docker images pulled, dependencies installed)
3. **Ready**: Component is available to handle actions
4. **Execution**: Actions are processed according to workflow requirements
5. **Shutdown**: Component resources are cleaned up

## Integration with Workflows

Components are referenced in workflows through jobs:

```yaml
workflow:
  jobs:
    - id: api-call
      component: http-client-id
      action: post-data
      input:
        data: ${input.payload}
        
    - id: process-result
      component: shell-processor
      input:
        result: ${api-call.output}
```

## Variable Interpolation

Components support dynamic configuration through variable interpolation:

- **Environment Variables**: `${env.API_KEY}`
- **Input Data**: `${input.field}`
- **Previous Results**: `${previous-job.output}`
- **Type Conversion**: `${input.count as number}`
- **Default Values**: `${input.optional | default-value}`

## Error Handling

Components can be configured with error handling strategies:

```yaml
component:
  type: http-client
  retry_count: 3
  timeout: 30
  base_url: https://api.example.com
```

## Security Considerations

- **Credentials**: Store sensitive data in environment variables
- **Network**: Use HTTPS endpoints when possible
- **Isolation**: Consider Docker runtime for untrusted code execution
- **Access Control**: Limit file system access and network permissions

## Best Practices

1. **Naming**: Use descriptive component IDs that indicate their purpose
2. **Modularity**: Design components for specific, well-defined tasks
3. **Reusability**: Create generic components that can be used across workflows
4. **Configuration**: Use environment variables for deployment-specific settings
5. **Documentation**: Document custom actions and expected inputs/outputs
6. **Error Handling**: Implement appropriate retry and timeout strategies
7. **Resource Management**: Set appropriate concurrency limits for resource-intensive operations

## Next Steps

- Browse individual component documentation in the [components/](components/) directory
- See [workflow.md](workflow.md) for information on using components in workflows
- Check [examples/](../../examples/) for real-world component configurations