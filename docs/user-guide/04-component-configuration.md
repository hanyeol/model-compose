# Chapter 4: Component Configuration

This chapter covers various component types, definition methods, input/output mapping, and reusability patterns in model-compose.

---

## 4.1 Component Types

model-compose provides various component types for performing different tasks.

### Available Component Types

| Type | Purpose | Main Use Cases |
|------|---------|---------------|
| `agent` | Autonomous AI agent | ReAct loop with tool use via workflows |
| `http-client` | External API calls | REST API integration for OpenAI, ElevenLabs, etc. |
| `http-server` | Provide HTTP service | Implement custom HTTP API endpoints |
| `websocket-client` | WebSocket client | Real-time streaming to remote WebSocket servers |
| `websocket-server` | Provide WebSocket service | Host WebSocket endpoints for real-time apps |
| `mcp-server` | Provide MCP service | Implement Model Context Protocol server |
| `mcp-client` | MCP client | Communicate with MCP servers |
| `model` | Run local AI models | Local model inference for text generation, image analysis, etc. |
| `agent-memory` | Agent conversation memory | Session-based chat history with windowing and summarization |
| `model-tokenizer` | Model tokenization | Token encoding, decoding, counting using model tokenizers |
| `model-trainer` | Train models | Fine-tuning, LoRA training |
| `datasets` | Load datasets | Load and process training/evaluation datasets |
| `vector-processor` | Vector math operations | Similarity, distance, top-k ranking, normalization, aggregation over embedding vectors |
| `vector-store` | Vector DB integration | RAG systems with Chroma, Milvus, etc. |
| `graph-store` | Graph DB integration | Knowledge graphs, social networks with Neo4j, ArangoDB |
| `search-engine` | Full-text search | BM25-ranked keyword search with SQLite FTS5 |
| `key-value-store` | Key-value storage | Caching, session management with in-memory, Redis, or SQLite backends |
| `file-store` | File/object storage | Local filesystem, AWS S3, GCP Storage, Azure Blob, SFTP with streaming I/O |
| `workflow` | Call workflows | Execute other workflows as subroutines |
| `shell` | Execute shell commands | Run scripts, system commands |
| `text-splitter` | Split text | Split documents into chunks |
| `text-parser` | Parse structured data | Extract JSON, YAML, XML, tables, lists, or regex matches from noisy free-form text |
| `text-renderer` | Render templates | Render a template string into text — for assembling prompts and other outputs |
| `image-processor` | Process images | Image transformation, resizing, filters, etc. |
| `image-drawing` | Draw on images | Shapes, text, and bitmaps via Pillow ImageDraw — bounding boxes, labels, keypoints, masks |
| `image-compressor` | Compress images | PNG compression via Pillow, oxipng, or pngquant |
| `image-analyzer` | Measure image properties | Luma statistics (brightness, contrast, exposure, darkness), texture/structure (sharpness, noise, flat regions), color (palette, color variety) via Pillow + numpy; plus gradient, edge structure, multi-scale texture, and lit/ink structure via OpenCV |
| `video-scene-detector` | Detect video scenes | Scene change detection with PySceneDetect or FFmpeg (for deep-learning cut detection, use the `shot-boundary-detection` model task) |
| `video-gradual-scene-detector` | Detect gradual scene transitions | Scan a frame sequence for fades / dissolves / wipes / slides that hard-cut detectors miss, with Farneback optical-flow gating to reject pans and zooms within one take (OpenCV) |
| `video-converter` | Convert video | Transcode/reformat video (container, codec, resolution, etc.) |
| `video-encoder` | Encode video | Encode PIL frames into a video, or re-encode existing video, with optional audio track (ffmpeg) |
| `video-frame-extractor` | Extract video frames | Decode video into PIL frames with sampling and time range support |
| `video-frame-analyzer` | Measure frame-sequence properties | Temporal noise, pair differences, zero-pixel share (numpy), moving pairs, duplicate-frame pulldown cadence (24→30 fps), sharpness oscillation (frame-interpolation fingerprint), picture-box geometry (letterbox / pillarbox), shot-wide palette (OpenCV) |
| `video-motion-estimator` | Estimate frame-pair motion | Lucas-Kanade feature tracking + RANSAC similarity fit: rigid motion (`zoom_per_s`, `pan_px_per_s`, inlier ratio) and Ken Burns detection (still-content-with-camera-move score) via OpenCV |
| `video-scene-transition-classifier` | Label scene boundaries | Classify each scene boundary from `video-scene-detector` as `cut`, `jump`, `dissolve`, `fade_in`, `fade_out`, `flash`, `wipe`, `slide`, `blur`, or `unknown` via numpy; the `opencv` driver adds motion-hidden cut labels (`whip`, `zoom`, `spin`, `shake`, `glitch`) via feature tracking + affine estimation |
| `html-frame-renderer` | Render HTML as video frames | Drive an HTML/CSS/JS animation via a `window.render(t)` contract and capture each frame as a PIL image |
| `video-clipper` | Clip video segments | Cut one or more time ranges from a video, losslessly via ffmpeg stream copy |
| `video-mixer` | Composite videos | Concat videos end-to-end or overlay one/more videos on a base (watermark, PIP) via ffmpeg |
| `video-processor` | Per-frame video DSP | Resize, crop, pad, flip, rotate, speed change (A/V-synced via `setpts` + `atempo`), and single-pass zoom animations (`zoompan`) via ffmpeg |
| `video-analyzer` | Measure video properties | Black frames, freezes, brightness, and motion summary via ffmpeg filters |
| `audio-extractor` | Extract audio | Pull audio streams out of video or other media files |
| `audio-converter` | Convert audio | Transcode/reformat audio (codec, sample rate, channels, etc.) |
| `audio-feature-extractor` | Extract audio features | Per-frame spectrum bands or waveform points for visualizations |
| `audio-analyzer` | Measure audio levels | Loudness (LUFS/LRA), peak, RMS/gain, clipping, and silence via ffmpeg filters |
| `music-segment-detector` | Detect music segment boundaries | Structural segmentation of music (intro/verse/chorus) via chroma-CQT and Laplacian or agglomerative clustering |
| `music-analyzer` | Analyze music properties | Beats/BPM, onsets, tempogram, active regions, key/chroma/tonnetz, spectral brightness/flatness, and harmonic-vs-percussive ratio via librosa |
| `music-synthesizer` | Synthesize music from a score | Beat-timeline sequencer: instrument voices (kick, snare, hat, chord, whoosh, ...) placed on beats, with kick-driven sidechain ducking and a soft-clip/normalize/fade master chain |
| `music-pitch-corrector` | Correct vocal pitch | Offline Auto-Tune: snap each sung note to a scale (or follow a reference melody) and resynthesize via WORLD vocoder while preserving timbre |
| `music-score-loader` | Load symbolic music scores | Parse MIDI or MusicXML files into a `MusicScore` — parts (notes/lyrics/clefs) plus score-level tempos, time/key signatures, and harmonies; the symbolic counterpart to subtitle-loader |
| `music-score-renderer` | Render music scores to SVG/PDF/PNG | Rasterize MusicXML scores into per-page SVG (native), PDF (via svglib + reportlab), or PNG (via resvg-py) using Verovio for engraving |
| `audio-silence-detector` | Detect silence regions | Locate silent runs in audio using ffmpeg's `silencedetect` filter; useful for trimming dead air or splitting on quiet gaps |
| `audio-clipper` | Clip audio segments | Cut one or more time ranges from an audio file, losslessly via ffmpeg stream copy |
| `audio-mixer` | Combine audios | Concat audios end-to-end or overlay narration/SFX into a base with per-overlay timing, gain, pan, and fade via ffmpeg |
| `audio-processor` | Audio DSP chain | Rate/time (resample, speed, pitch-shift), EQ (highpass, lowpass, bell, shelves), dynamics (compressor, gate, limiter), spatial (chorus, delay, reverb), level (gain, normalize RMS/peak/LUFS), edit (trim edges/silence, fade in/out), and voice anonymization via pedalboard + librosa + soxr + pyloudnorm |
| `model-3d-loader` | Load 3D models | Ingest 3D asset files into the pipeline as a `Model3DStreamResource` — trimesh for exchange formats (glb/gltf/obj/ply/stl/fbx), headless Blender for `.blend` scenes with object selection and modifier evaluation |
| `model-3d-converter` | Convert 3D models | Transcode 3D assets between formats (glb/gltf/obj/stl/ply/dae/off/3mf) via trimesh |
| `model-3d-analyzer` | Analyze 3D model properties | Measure 3D asset properties without transforming it — mass center, bounds, volume, surface area, topology, connected components, convex hull, OBB, inertia, mesh quality, holes, principal axes, curvature, point density, color stats — via trimesh (+ scipy for point density); on assembled models also engagements, interference, degrees of freedom, statics and joint strength |
| `model-3d-assembler` | Assemble 3D models from parts | Place catalog parts by mating their ports, following an assembly spec; parts catalog and connection rules are data; output is a glTF scene carrying the assembly graph |
| `camera-pose-estimator` | Recover camera poses from photos | Structure-from-Motion reconstruction (SIFT + incremental mapping) via COLMAP/pycolmap; returns per-image poses plus a COLMAP-format workspace ready for 3DGS/NeRF/mesh downstream |
| `media-inspector` | Inspect media metadata | Probe codecs, duration, resolution, EXIF/GPS via ffprobe or exiftool without decoding |
| `media-downloader` | Download media from URL | Fetch audio or video from YouTube, Vimeo, etc. via yt-dlp; returns a stream ready for downstream processing |
| `subtitle-loader` | Load subtitles | Fetch subtitles from a URL (yt-dlp) or parse a local file / upload / raw text into segments with start/end/duration/text |
| `document-loader` | Load and chunk documents | Parse PDF/DOCX/HTML/etc. into a streaming sequence of chunk records with metadata (docling structural chunkers, or pypdf for lightweight page extraction) |
| `web-scraper` | Scrape web pages | Extract data from websites using CSS/XPath |
| `web-browser` | Browser automation | Full browser control via Chrome DevTools Protocol |
| `screen-capture` | Capture local screen and audio | Live desktop, region, window, or microphone/system audio as continuous encoded streams |
| `audio-capture` | Capture local audio | Live microphone or system loopback as a continuous encoded stream |
| `video-capture` | Capture local camera | Live webcam, capture card, or virtual camera as a continuous encoded stream |
| `rtmp-publisher` | Publish to RTMP endpoints | Live-stream video, frames, or audio to YouTube Live, Twitch, Facebook Live, etc. (ffmpeg) |
| `video-playback` | Play video locally | Open a native window and play a video source via ffplay, with audio routed to the system default output |

### Component Selection Guide

**External API Integration**
- OpenAI, Anthropic, etc. → `http-client`
- Custom REST API → `http-client`

**Local AI Models**
- Local inference → `model`
- Vision tasks (face/pose/hand/object detection or image segmentation on local images) → `model` with `task: face-detection`, `task: pose-detection`, `task: hand-detection`, `task: object-detection`, or `task: image-segmentation` (see [Model Component reference](../reference/compose/components/model.md))
- vLLM, Ollama, etc. backend usage → `http-server`
- Training → `model-trainer`

**Data Processing**
- Conversation memory → `agent-memory`
- Vector math (similarity, top-k, normalization, aggregation) → `vector-processor`
- Vector storage → `vector-store`
- Graph storage → `graph-store`
- Full-text search → `search-engine`
- Key-value storage → `key-value-store`
- File/object storage → `file-store`
- Text splitting → `text-splitter`
- Structured extraction from free-form text (JSON/YAML/XML/table/list/regex) → `text-parser`
- Prompt / text template rendering (render a template string into text) → `text-renderer`
- Image processing (resize, crop, filters, overlay, mosaic/fill regions) → `image-processor`
- Image drawing (bounding boxes, labels, keypoints, mask overlays) → `image-drawing`
- Image compression (PNG) → `image-compressor`
- Image analysis (brightness, contrast, sharpness/blur, exposure clipping, darkness, noise, flat regions, palette, color variety, gradient, edge structure, multi-scale texture, lit/ink structure) → `image-analyzer`
- Video scene detection → `video-scene-detector`
- Gradual scene transitions (fades / dissolves / wipes / slides that hard-cut detectors miss) → `video-gradual-scene-detector`
- Video frame extraction → `video-frame-extractor`
- Frame-sequence analysis (temporal noise, pair differences, zero-pixel share, moving pairs, pulldown cadence, sharpness oscillation) → `video-frame-analyzer`
- Frame-pair motion estimation (rigid zoom/pan rates, Ken Burns detection) → `video-motion-estimator`
- Scene transition labeling (cut/jump/dissolve/fade/flash/wipe/slide/blur on boundaries from `video-scene-detector`, plus whip/zoom/spin/shake/glitch via opencv) → `video-scene-transition-classifier`
- HTML/CSS/JS animation → video frames → `html-frame-renderer`
- Video encoding (frames → video, or re-encoding) → `video-encoder`
- Video / audio clipping (cut time ranges losslessly) → `video-clipper` / `audio-clipper`
- Video mixing (concat / overlay for watermarks and PIP) → `video-mixer`
- Video per-frame DSP (resize, crop, pad, flip, rotate, speed change with synced audio, single-pass zoom animation) → `video-processor`
- Video analysis (black frames, freezes, brightness, motion) → `video-analyzer`
- Audio mixing (concat / overlay for narration over background, layered SFX) → `audio-mixer`
- Audio DSP (speed / pitch-shift, EQ, compressor, normalize, trim silence, fade in/out, voice anonymization) → `audio-processor`
- Audio feature extraction (spectrum / waveform for visualization) → `audio-feature-extractor`
- Audio analysis (loudness, peak, gain, clipping, silence detection) → `audio-analyzer`
- Music segment detection (structural boundaries: intro/verse/chorus) → `music-segment-detector`
- Music analysis (beats/BPM, onsets, tempogram, key, chroma, tonnetz, brightness, flatness, harmonicity) → `music-analyzer`
- Music synthesis (build a WAV from a beat-timeline score with drums, chords, whooshes, and sidechain ducking) → `music-synthesizer`
- Vocal pitch correction (snap sung notes to a scale or reference melody via WORLD vocoder) → `music-pitch-corrector`
- Music score loading (parse MIDI/MusicXML into a `MusicScore` — parts, tempos, time/key signatures, harmonies) → `music-score-loader`
- Music score rendering (MusicXML → per-page SVG/PDF/PNG via Verovio engraving) → `music-score-renderer`
- Silence detection (locate silent regions for trimming or splitting) → `audio-silence-detector`
- Media metadata inspection (probe codecs, duration, EXIF/GPS) → `media-inspector`
- Media downloading from URL (YouTube, Vimeo, etc.) → `media-downloader`
- Subtitle loading (fetch from URL via yt-dlp, or parse local file / upload / raw text) → `subtitle-loader`
- Document loading and chunking (PDF/DOCX/HTML into streaming chunk records for embedding or retrieval) → `document-loader`
- 3D model loading (glb/gltf/obj/ply/stl/fbx/.blend into a canonical `Model3DStreamResource`; Blender driver for scene object/collection selection and modifier evaluation) → `model-3d-loader`
- 3D model format conversion (glb/gltf/obj/stl/ply/dae/off/3mf) → `model-3d-converter`
- 3D model analysis (mass center, bounds, volume, surface area, topology, connected components, convex hull, OBB, inertia, mesh quality, holes, principal axes, curvature, point density, color stats) → `model-3d-analyzer`
- Assembling parts by their ports, then checking engagements, collisions, mobility, tip-over and joint strength → `model-3d-assembler` + `model-3d-analyzer`
- Camera pose recovery from photos (Structure-from-Motion via COLMAP; produces COLMAP-format workspace for 3DGS/NeRF/mesh pipelines) → `camera-pose-estimator`
- Web scraping → `web-scraper`

**Browser Automation**
- Full browser control (CDP) → `web-browser`

**Live Capture**
- Local screen / region / window / system audio as a live source → `screen-capture`
- Local microphone or system audio as a live source → `audio-capture`
- Local camera / capture card / virtual camera as a live source → `video-capture`

**Live Broadcasting**
- Publish video / frames / audio to RTMP endpoints (YouTube Live, Twitch, Facebook Live, etc.) → `rtmp-publisher`

**Local Playback**
- Play a video file / URL / stream in a native window on the host machine → `video-playback`

**AI Agents**
- Autonomous tool-using agents → `agent`

**Workflow Composition**
- Sub-workflows → `workflow`
- System tasks → `shell`

---

## 4.2 Defining Components

### Basic Structure

All components follow this basic structure:

```yaml
components:
  - id: unique-component-id
    type: component-type
    # Type-specific settings...
    output:
      # Output mapping...
```

### Required Properties

- `id`: Unique component identifier
- `type`: Component type

### Optional Properties

- `output`: Output data mapping
- `actions`: Multiple action definitions (multi-action component)

### Single Action vs Multi-Action Components

Components can be defined as single action or multi-action.

#### Single Action Component

A component that performs only one task, with action-specific fields wrapped under `action:`:

```yaml
components:
  - id: send-email
    type: http-client
    action:
      endpoint: https://api.email.com/send
      method: POST
      headers:
        Authorization: Bearer ${env.EMAIL_API_KEY}
      body:
        to: ${input.to}
        subject: ${input.subject}
        body: ${input.body}
      output: ${response}
```

Usage:
```yaml
workflow:
  jobs:
    - component: send-email
      input:
        to: "user@example.com"
        subject: "Welcome"
        body: "Hello!"
```

#### Multi-Action Component

Define multiple tasks within a single component:

```yaml
components:
  - id: email-service
    type: http-client
    base_url: https://api.email.com
    headers:
      Authorization: Bearer ${env.EMAIL_API_KEY}
      Content-Type: application/json
    actions:
      - id: send
        path: /send
        method: POST
        body:
          to: ${input.to}
          subject: ${input.subject}
          body: ${input.body}
        output: ${response}

      - id: get-status
        path: /status/${input.message_id}
        method: GET
        output: ${response.status}

      - id: list-templates
        path: /templates
        method: GET
        output: ${response.templates}
```

Usage:
```yaml
workflow:
  jobs:
    - id: send
      component: email-service
      action: send
      input:
        to: "user@example.com"
        subject: "Welcome"
        body: "Hello!"
      output:
        message_id: ${output.id}

    - id: check
      component: email-service
      action: get-status
      input:
        message_id: ${jobs.send.output.message_id}
```

#### When to Use Multi-Action?

**Multi-action is suitable when:**
- Using multiple endpoints of the same API service
- Sharing common authentication/headers
- Logically grouping related tasks

**Single action is suitable when:**
- Simple and independent tasks
- Limited reuse for specific tasks
- Rapid prototyping

---

## 4.3 Input/Output Mapping

### Input Mapping

How to pass data to components:

#### Method 1: Direct Mapping

```yaml
components:
  - id: translator
    type: http-client
    action:
      endpoint: https://api.translate.com/v1/translate
      body:
        text: ${input.text}
        target_lang: ${input.language}
```

Usage in workflow:
```yaml
workflow:
  jobs:
    - component: translator
      input:
        text: "Hello"
        language: "ko"
```

#### Method 2: Pass Entire Input

```yaml
components:
  - id: processor
    type: http-client
    action:
      endpoint: https://api.example.com/process
      body: ${input}  # Pass entire input as-is
```

### Output Mapping

How to extract component results:

#### Basic Output

```yaml
components:
  - id: chatgpt
    type: http-client
    action:
      endpoint: https://api.openai.com/v1/chat/completions
      body:
        model: gpt-4o
        messages: ${input.messages}
      output:
        content: ${response.choices[0].message.content}
        tokens: ${response.usage.total_tokens}
```

Usage in workflow:
```yaml
workflow:
  jobs:
    - component: chatgpt
      output:
        answer: ${output.content}  # Component output's content field
        usage: ${output.tokens}     # Component output's tokens field
```

#### Full Response Output

```yaml
components:
  - id: api-call
    type: http-client
    action:
      endpoint: https://api.example.com/data
      output: ${response}  # Full response
```

#### With Type Conversion

```yaml
components:
  - id: image-gen
    type: http-client
    action:
      endpoint: https://api.images.com/generate
      output: ${response.image as image/png;base64}
```

### Input/Output Flow Example

```yaml
components:
  - id: step1
    type: http-client
    action:
      endpoint: https://api1.com/process
      body:
        data: ${input.raw_data}
      output:
        processed: ${response.result}

  - id: step2
    type: http-client
    action:
      endpoint: https://api2.com/analyze
      body:
        data: ${input.processed_data}
      output:
        analysis: ${response.insights}

workflow:
  jobs:
    - id: process
      component: step1
      input:
        raw_data: ${input.data}
      output:
        result: ${output.processed}

    - id: analyze
      component: step2
      input:
        processed_data: ${jobs.process.output.result}
      output:
        final: ${output.analysis}
```

---

## 4.4 Reusability Patterns

### Pattern 1: Separate Components by Model

Assign clear responsibilities by separating components by model or service:

```yaml
components:
  # OpenAI GPT-4o dedicated
  - id: gpt4o
    type: http-client
    action:
      endpoint: https://api.openai.com/v1/chat/completions
      headers:
        Authorization: Bearer ${env.OPENAI_API_KEY}
        Content-Type: application/json
      body:
        model: gpt-4o
        messages: ${input.messages}
        temperature: ${input.temperature | 0.7}
      output:
        content: ${response.choices[0].message.content}
        tokens: ${response.usage.total_tokens}

  # Anthropic Claude dedicated
  - id: claude
    type: http-client
    action:
      endpoint: https://api.anthropic.com/v1/messages
      headers:
        x-api-key: ${env.ANTHROPIC_API_KEY}
        anthropic-version: "2023-06-01"
        Content-Type: application/json
      body:
        model: claude-3-5-sonnet-20241022
        messages: ${input.messages}
        max_tokens: ${input.max_tokens | 1024}
      output:
        content: ${response.content[0].text}

  # TTS dedicated
  - id: elevenlabs-tts
    type: http-client
    action:
      endpoint: https://api.elevenlabs.io/v1/text-to-speech/${input.voice_id}
      headers:
        xi-api-key: ${env.ELEVENLABS_API_KEY}
        Content-Type: application/json
      body:
        text: ${input.text}
        model_id: eleven_multilingual_v2
      output: ${response as base64}
```

### Pattern 2: Multi-Action Component

Define multiple actions for one service:

```yaml
components:
  - id: slack
    type: http-client
    base_url: https://slack.com/api
    headers:
      Authorization: Bearer ${env.SLACK_TOKEN}
    actions:
      - id: send-message
        path: /chat.postMessage
        method: POST
        body:
          channel: ${input.channel}
          text: ${input.text}
        output: ${response}

      - id: list-channels
        path: /conversations.list
        method: GET
        output: ${response.channels}

      - id: get-user
        path: /users.info
        method: GET
        params:
          user: ${input.user_id}
        output: ${response.user}
```

Usage:
```yaml
workflow:
  jobs:
    - id: send
      component: slack
      action: send-message
      input:
        channel: "#general"
        text: "Hello!"

    - id: list
      component: slack
      action: list-channels
```

### Pattern 3: Component Chaining

Compose complex logic by combining small components:

```yaml
components:
  - id: fetch-data
    type: http-client
    action:
      endpoint: https://api.data.com/fetch
      output: ${response.data}

  - id: process-data
    type: shell
    command: [python, process.py, ${input.data}]
    output:
      result: ${stdout}

  - id: save-result
    type: http-client
    action:
      endpoint: https://api.storage.com/save
      method: POST
      body:
        data: ${input.data}
      output: ${response}

workflow:
  jobs:
    - id: fetch
      component: fetch-data
      output:
        raw: ${output}

    - id: process
      component: process-data
      input:
        data: ${jobs.fetch.output.raw}
      output:
        processed: ${output.result}

    - id: save
      component: save-result
      input:
        data: ${jobs.process.output.processed}
```

Structure diagram:
```mermaid
graph LR
    fetch["Job: fetch"]
    process["Job: process"]
    save["Job: save"]

    fetch -->|raw data| process
    process -->|processed data| save

    fetch -.-> comp1[[Component:<br/>fetch-data]]
    process -.-> comp2[[Component:<br/>process-data]]
    save -.-> comp3[[Component:<br/>save-result]]
```

### Pattern 4: Environment-Specific Components

Use different endpoints based on environment:

```yaml
# base.yml
components:
  - id: api-client
    type: http-client
    action:
      endpoint: ${env.API_ENDPOINT}/process
      headers:
        Authorization: Bearer ${env.API_KEY}
      body: ${input}
      output: ${response}
```

```bash
# Development environment
export API_ENDPOINT=https://dev-api.example.com
export API_KEY=dev-key
model-compose up

# Production environment
export API_ENDPOINT=https://api.example.com
export API_KEY=prod-key
model-compose up
```

### Pattern 5: Workflow Modularization

Reuse workflows as components:

```yaml
components:
  - id: preprocess
    type: workflow
    workflow: preprocessing

workflows:
  - id: preprocessing
    jobs:
      - id: clean
        component: data-cleaner
      - id: normalize
        component: normalizer

  - id: main
    jobs:
      - id: preprocess
        component: preprocess
        input: ${input.raw_data}

      - id: analyze
        component: analyzer
        input: ${jobs.preprocess.output}
```

Structure diagram:
```mermaid
graph LR
    subgraph main["Workflow: main"]
        direction TB
        job1["Job: preprocess"]
        job2["Job: analyze"]
    end

    subgraph wf2["Workflow: preprocessing"]
        direction TB
        job3["Job: clean"]
        job4["Job: normalize"]
    end

    comp1[[Component:<br/>preprocess]]

    job1 -.->|①| comp1
    comp1 -.->|②| wf2
    job3 -->|③| job4
    wf2 -.->|④| job1
    job1 -->|⑤| job2
```

---

## 4.5 Runtime Configuration

Components can execute in different runtime environments depending on your needs. The runtime determines where and how components run.

### Available Runtimes

model-compose supports four runtime types:

| Runtime | Isolation | Speed | Overhead | Best For |
|---------|-----------|-------|----------|----------|
| `embedded` | None | Fast | Minimal | Lightweight tasks, default choice |
| `process` | Process-level | Medium | Medium | Heavy models, GPU isolation |
| `virtualenv` | Process + dependencies | Medium (slow first run) | Medium | Per-component Python versions or conflicting packages |
| `docker` | Container-level | Slow | High | Production deployments |

### Embedded Runtime (Default)

Runs components in the same process as the controller.

```yaml
components:
  - id: text-generator
    type: model
    runtime: embedded  # or omit (embedded is default)
    task: text-generation
    model: gpt2
```

**When to use:**
- Simple API calls
- Lightweight models
- Fast response required
- Development and testing

### Process Runtime

Runs components in separate Python processes with isolated memory.

```yaml
components:
  - id: heavy-model
    type: model
    runtime: process
    task: text-generation
    model: meta-llama/Llama-3.1-70B
```

**When to use:**
- Large models (70B+ parameters)
- Multiple GPU utilization
- Blocking operations
- Crash isolation needed

**Advanced configuration:**

```yaml
components:
  - id: model-gpu-0
    type: model
    runtime:
      type: process
      env:
        CUDA_VISIBLE_DEVICES: "0"
      start_timeout: 120
      stop_timeout: 30
    task: image-generation
    model: stabilityai/stable-diffusion-xl-base-1.0
```

**Multi-GPU example:**

```yaml
components:
  - id: model-gpu-0
    type: model
    runtime:
      type: process
      env:
        CUDA_VISIBLE_DEVICES: "0"
    model: gpt2-large

  - id: model-gpu-1
    type: model
    runtime:
      type: process
      env:
        CUDA_VISIBLE_DEVICES: "1"
    model: stabilityai/stable-diffusion-v1-5

workflows:
  - id: multi-gpu-workflow
    jobs:
      - id: text
        component: model-gpu-0
        action: generate
      - id: image
        component: model-gpu-1
        action: generate
```

### Virtualenv Runtime

Runs components inside an isolated Python virtual environment so each component can carry its own dependency stack without needing Docker.

```yaml
components:
  - id: training-job
    type: shell
    runtime: virtualenv
    command: [python, train.py]
```

**When to use:**
- Components that pin to a specific Python version
- Components whose pip dependencies conflict with the host or with each other
- You want isolation lighter than Docker but stronger than a plain subprocess

**How it works:**
- A venv is created at `.runtime/components/<id>/venv` (configurable via `path`)
- model-compose copies the running `mindor` source and installs `requirements.txt` into the venv
- The worker subprocess runs on the venv's Python and communicates with the controller over a pipe
- The first start is slow (pip install); subsequent starts skip reinjection while the host `mindor` version is unchanged

**Advanced configuration:**

```yaml
components:
  - id: training-job
    type: shell
    runtime:
      type: virtualenv
      driver: pyenv          # 'python' (current interpreter) or 'pyenv' (specific version)
      python: "3.12.0"       # required when driver is 'pyenv'
      path: .venv/training   # default: .runtime/components/<id>/venv
      env:
        CUDA_VISIBLE_DEVICES: "0"
      start_timeout: 300s
      stop_timeout: 30s
    command: [python, train.py]
```

To force a clean reinstall, delete the venv directory under `.runtime/components/<id>/` (or whatever `path` points to).

### Docker Runtime

Runs components in isolated Docker containers.

```yaml
components:
  - id: isolated-model
    type: model
    runtime: docker
    task: text-generation
    model: meta-llama/Llama-3.1-70B
```

**When to use:**
- Production deployments
- Security-critical workloads
- Reproducible environments
- Multi-tenant scenarios

### Runtime Selection Guide

**Embedded** → Start here for most use cases
**Process** → Upgrade when you need isolation or heavy workloads
**Virtualenv** → Pick when components need their own Python version or pip dependencies
**Docker** → Use for production and security requirements

---

## 4.6 Component Best Practices

### 1. Clear Naming

```yaml
# Good
- id: openai-gpt4o-chat
- id: elevenlabs-tts-multilingual
- id: slack-send-message

# Bad
- id: comp1
- id: api
- id: process
```

### 2. Document Input/Output

```yaml
components:
  - id: translator
    type: http-client
    # Input: { text: string, target_lang: string }
    # Output: { translated: string, detected_lang: string }
    action:
      endpoint: https://api.translate.com/v1/translate
      body:
        text: ${input.text}
        target: ${input.target_lang}
      output:
        translated: ${response.translation}
        detected_lang: ${response.source_language}
```

### 3. Use Environment Variables

```yaml
# Good - Use environment variables
components:
  - id: api-client
    type: http-client
    action:
      endpoint: ${env.API_ENDPOINT}
      headers:
        Authorization: Bearer ${env.API_KEY}

# Bad - Hardcoding
components:
  - id: api-client
    type: http-client
    action:
      endpoint: https://api.example.com
      headers:
        Authorization: Bearer sk-hardcoded-key
```

---

## Next Steps

Try it yourself:
- Experiment with different component types
- Build a reusable component library
- Break down complex workflows into small components

---

**Next Chapter**: [5. Writing Workflows](./05-writing-workflows.md)
