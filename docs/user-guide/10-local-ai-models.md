# Chapter 10: Working with Local AI Models

This chapter covers how to use local AI models with model-compose.

---

## 10.1 Local Model Overview

### What are Local Models?

Local models are AI models that run directly on your system without external APIs. model-compose supports various drivers and model formats, providing a flexible model execution environment.

### Supported Model Drivers

model-compose supports the following model drivers:

| Driver | Description | Primary Use Cases |
|--------|-------------|-------------------|
| `huggingface` | HuggingFace transformers | General-purpose inference, widest model support |
| `unsloth` | Unsloth optimized models | Fast fine-tuning, memory-efficient training |
| `vllm` | vLLM inference engine | High-performance LLM serving, production deployment |
| `llamacpp` | llama.cpp engine | CPU inference, GGUF format, low-resource environments |
| `custom` | Custom implementation | Special models, custom logic |

### Supported Model Formats

Various model formats are supported:

| Format | Description | Compatible Drivers |
|--------|-------------|-------------------|
| `pytorch` | PyTorch default format (.bin, .pt) | huggingface, unsloth |
| `safetensors` | Safe tensor storage format | huggingface, unsloth |
| `onnx` | Optimized cross-platform format | custom |
| `gguf` | llama.cpp quantized format | llamacpp |
| `tensorrt` | NVIDIA TensorRT optimized | custom |

### Pros and Cons of Local Models

**Pros:**
- **Cost savings**: No API call costs
- **Privacy**: Data never leaves your system
- **Offline execution**: No internet connection required
- **Customization**: Apply fine-tuning, LoRA adapters
- **Low latency**: No network delays (depending on local hardware)

**Cons:**
- **Hardware requirements**: GPU memory and compute power needed
- **Model size**: Large model files to download and store
- **Configuration complexity**: Environment setup, dependency management
- **Performance constraints**: Large models require high-end GPUs

### Basic Usage

**Simple model loading (HuggingFace)**
```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  # Default driver is huggingface
```

**Specifying driver**
```yaml
component:
  type: model
  task: text-generation
  driver: unsloth  # Use Unsloth driver
  model: unsloth/llama-2-7b-bnb-4bit
```

**Loading local files**
```yaml
component:
  type: model
  task: text-generation
  model:
    provider: local
    path: /path/to/model
    format: pytorch
```

**GGUF format**
```yaml
component:
  type: model
  task: text-generation
  driver: llamacpp
  model:
    provider: local
    path: /models/llama-2-7b-chat.Q4_K_M.gguf
    format: gguf
```

---

## 10.2 Model Installation and Setup

### Specifying Model Sources

model-compose can load models through two providers:

#### 1. HuggingFace Hub (provider: huggingface)

**Simple method (string)**
```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  # Automatically loads from HuggingFace Hub
```

**Detailed configuration**
```yaml
component:
  type: model
  task: text-generation
  model:
    provider: huggingface
    repository: meta-llama/Llama-2-7b-hf
    revision: main                  # Branch or commit hash
    filename: pytorch_model.bin     # Specific file
    cache_dir: /custom/cache        # Cache directory
    local_files_only: false         # Use local cache only
    token: ${env.HUGGINGFACE_TOKEN} # Private model token
```

**HuggingFace configuration fields:**
- `repository`: HuggingFace model repository (required)
- `revision`: Model version or branch (default: `main`)
- `filename`: Specific file within repository (optional)
- `cache_dir`: Model file cache directory (default: `~/.cache/huggingface/`)
- `local_files_only`: Use local cache only (default: `false`)
- `token`: Private model access token (optional)

#### 2. Local Files (provider: local)

**Simple method (path string)**
```yaml
component:
  type: model
  task: text-generation
  model: /path/to/model
  # Automatically recognized as local path
```

**Detailed configuration**
```yaml
component:
  type: model
  task: text-generation
  model:
    provider: local
    path: /path/to/model
    format: pytorch  # pytorch, safetensors, onnx, gguf, tensorrt
```

**Local configuration fields:**
- `path`: Model file or directory path (required)
- `format`: Model file format (default: `pytorch`)

**Local path recognition rules:**

Strings starting with these patterns are automatically recognized as local paths:
- Absolute path: `/path/to/model`
- Relative path: `./model`, `../model`
- Home directory: `~/models/model`
- Windows drive: `C:\models\model`

Others are recognized as HuggingFace Hub repositories:
- `meta-llama/Llama-2-7b-hf`
- `gpt2`
- `username/custom-model`

### HuggingFace Model Download

Models are automatically downloaded on first run, and required packages are installed automatically:

```yaml
component:
  type: model
  task: chat-completion
  model: meta-llama/Llama-2-7b-chat-hf
  # Downloaded to ~/.cache/huggingface/ on first run
```

Manual download:
```bash
# Pre-download with HuggingFace CLI
pip install huggingface-hub
huggingface-cli download meta-llama/Llama-2-7b-chat-hf
```

### Model Cache Location

Model files model-compose downloads outside the HuggingFace Hub land under one directory, `~/.cache/mindor/models/<family>/` (for example `sonic/`, `musetalk/`, `wav2lip/`, ...). This includes side weights that upstream packages normally fetch into `site-packages` or the current directory.

HuggingFace Hub models stay in the standard HuggingFace cache (`~/.cache/huggingface/`, or wherever `HF_HOME` / `HF_HUB_CACHE` point), shared with your other HuggingFace tools.

Move the tree with `MINDOR_CACHE_HOME` (the models land in `$MINDOR_CACHE_HOME/models/`).

### Accessing Private Models

```yaml
component:
  type: model
  task: text-generation
  model:
    provider: huggingface
    repository: meta-llama/Llama-2-7b-hf
    token: ${env.HUGGINGFACE_TOKEN}
```

Environment variable setup:
```bash
export HUGGINGFACE_TOKEN=hf_your_token_here
model-compose up
```

### Using Specific Model Versions

```yaml
component:
  type: model
  task: text-generation
  model:
    provider: huggingface
    repository: meta-llama/Llama-2-7b-hf
    revision: v1.0  # Specific tag
    # Or commit hash: revision: a1b2c3d4
```

### Offline Mode

```yaml
component:
  type: model
  task: text-generation
  model:
    provider: huggingface
    repository: gpt2
    local_files_only: true  # Load from local cache only
```

---

## 10.3 Supported Task Types

model-compose supports the following task types:

| Task | Description | Primary Use Cases |
|------|-------------|-------------------|
| `text-generation` | Text generation | Story writing, code generation |
| `chat-completion` | Conversational completion | Chatbots, assistants |
| `text-to-text` | Seq2seq text transforms | Translation, summarization, paraphrasing |
| `text-classification` | Text classification | Sentiment analysis, topic classification |
| `text-embedding` | Text embedding | Semantic search, RAG |
| `text-reranking` | Query-document scoring | Rerank retrieval results in RAG pipelines |
| `typed-decision` | Typed classification with per-candidate probabilities | Routing, policy checks, structured triage |
| `image-to-text` | Image captioning | Image description, VQA |
| `image-text-to-text` | Multimodal image + text generation | Visual reasoning, multimodal chat |
| `image-embedding` | Image embedding | Visual search, image dedup, clustering |
| `image-text-scoring` | Image-caption alignment score | CLIPScore quality gate, caption ranking, zero-shot classification |
| `video-embedding` | Video embedding | Semantic video search, dedup, clustering |
| `video-text-scoring` | Video-caption alignment score | Text-to-video quality gate, zero-shot video classification, video retrieval ranking |
| `image-generation` | Image generation | Text-to-image conversion |
| `image-upscaling` | Image upscaling | Resolution enhancement |
| `text-to-speech` | Text-to-speech synthesis | Voice generation, cloning, design |
| `speech-to-text` | Speech recognition | Transcription, subtitles |
| `speaker-diarization` | Who spoke when | Per-speaker turns for meetings, interviews |
| `voice-activity-detection` | Detect speech segments in audio | Pre-ASR silence filtering, subtitle splitting |
| `face-detection` | Face detection | Locate faces in images |
| `pose-detection` | Pose detection | Keypoint estimation |
| `hand-detection` | Hand detection | Per-hand 21-point landmarks with handedness |
| `object-detection` | Object detection | Detect objects with class labels and bounding boxes |
| `image-segmentation` | Image segmentation | Generate per-region binary masks (automatic or box-prompted) |
| `text-to-video` | Video generation from text | Prompt-driven short video clips |
| `image-to-video` | Video generation from an image | Animate a still image, optionally guided by a prompt |
| `video-to-video` | Video transformation from a source clip | Restyle a clip with a prompt (AnimateDiff) or drive a reference character with the input's pose/expression (Wan-Animate) |
| `image-to-3d` | 3D mesh generation from a single image | Turn a reference image into a textured GLB asset |
| `model-3d-rigging` | Auto-rigging for an existing 3D mesh | Generate skeleton + skin weights for a static OBJ/FBX/GLB and emit a rigged GLB |
| `face-embedding` | Face embedding | Face recognition, comparison |
| `face-tracking` | Face tracking | Track identities across video frames with timecoded segments |
| `active-speaker-detection` | Active speaker detection | Decide which on-screen face is speaking at each moment, given frames, audio, and face-tracking detections |
| `face-emotion-classification` | Facial expression classification | Label a face crop with an emotion (anger, happiness, surprise, etc.) and a per-class probability distribution |
| `pose-tracking` | Pose tracking | Track people (as poses) across video frames with per-track timecoded segments |
| `object-tracking` | Object tracking | Track objects across video frames with per-track timecoded segments |
| `shot-boundary-detection` | Shot boundary detection | Detect hard cuts in a video with per-shot start/end timecodes |
| `music-generation` | Music generation | Audio/music synthesis |
| `music-source-separation` | Music source separation | Split a mix into vocals / drums / bass / other stems |
| `music-transcription` | Music transcription | Convert audio recordings into MIDI + note events |
| `music-beat-tracking` | Music beat tracking | Detect beat and downbeat positions in a music recording |
| `music-pitch-estimation` | Music pitch estimation | Estimate the per-frame fundamental frequency (f0) of a monophonic recording |
| `talking-head` | Portrait-to-video lip-sync | Animate a still portrait with driving audio (identity synthesis) |
| `lip-sync` | Video-to-video lip-sync | Re-sync a face video's mouth movements to a new audio track |
| `motion-generation` | Motion generation | Generate 3D human / humanoid motion sequences from text prompts |

### 10.3.1 text-generation

Generates text based on prompts.

```yaml
component:
  type: model
  task: text-generation
  model: HuggingFaceTB/SmolLM3-3B
  action:
    prompt: ${input.prompt as text}
    params:
      max_output_length: 32768
      temperature: 0.7
      top_p: 0.9
```

**Key parameters:**
- `max_output_length`: Maximum tokens to generate
- `temperature`: Generation randomness (0.0~2.0, lower is more deterministic)
- `top_p`: Nucleus sampling threshold
- `top_k`: Top-K sampling
- `repetition_penalty`: Repetition prevention (1.0~2.0)

### 10.3.2 chat-completion

Processes conversational messages.

```yaml
component:
  type: model
  task: chat-completion
  model: HuggingFaceTB/SmolLM3-3B
  action:
    messages:
      - role: system
        content: ${input.system_prompt}
      - role: user
        content: ${input.user_prompt}
    params:
      max_output_length: 2048
      temperature: 0.7
```

**Message format:**
- `role`: `system`, `user`, `assistant`
- `content`: Message content

**Overriding the chat template:**

Set `chat_template` on the component to override the tokenizer's default Jinja template (applies to `huggingface`, `vllm`, and `llamacpp` drivers):

```yaml
component:
  type: model
  task: chat-completion
  model: HuggingFaceTB/SmolLM3-3B
  chat_template: |
    {%- for message in messages %}
    <|{{ message.role }}|>
    {{ message.content }}</s>
    {%- endfor %}
```

**Tool calling:**

Local chat-completion models can be configured to call tools you expose on the component. Declare a `tools` catalog and a `tool_call_parser` describing where tool calls appear in the model's raw output and how to decode them. The parser scans left-to-right: text outside a matched call stays as a `text` block in `content`, while each matched call becomes a `tool_call` block with a generated `id`.

Three body formats are supported — pick the one that matches your model's chat template:

```yaml
component:
  type: model
  task: chat-completion
  model: Qwen/Qwen2.5-7B-Instruct
  tools:
    - name: get_weather
      description: Get the current weather for a city.
      parameters:
        type: object
        properties:
          city: { type: string }
        required: [ city ]
  # Hermes / Qwen 2.5 / Qwen 3 mainline: <tool_call>{json}</tool_call>
  tool_call_parser:
    start_tag: '<tool_call>'
    end_tag:   '</tool_call>'
```

The three supported body formats:

- **`json`** (default) — the body between the markers is a JSON object (or array of objects). Used by Hermes-style templates (Qwen 2.5 / Qwen 3 mainline, Mistral `[TOOL_CALLS]`, Llama 3.1 `<|python_tag|>{...}`). Use `arguments_key` to point at a non-`arguments` field name (e.g., Llama 3.1 uses `parameters`).
- **`pythonic`** — the body is a Python call expression, e.g., `get_weather(city="Seoul")` or `[a(x=1), b(y=2)]`. Used by Llama 3.2 pythonic templates.
- **`xml`** — the body is an XML wrapper with repeated `<key>value</key>` argument pairs. Used by Qwen3-Coder's `<function=NAME><parameter=KEY>VALUE</parameter>...</function>` template. Each value is tried as JSON and falls back to its raw string.

For bodies where the name and arguments aren't JSON fields but literal substrings or a fenced block (e.g., DeepSeek V3/R1), configure `name_marker` and/or `arguments_marker` to pluck them out:

```yaml
# DeepSeek V3 / R1: nested batch envelope, name as body literal, arguments in a fenced JSON block
tool_call_parser:
  batch_start_tag: '<｜tool_calls_begin｜>'
  batch_end_tag:   '<｜tool_calls_end｜>'
  start_tag:       '<｜tool_call_begin｜>'
  end_tag:         '<｜tool_call_end｜>'
  name_marker:
    prefix: 'function<｜tool_sep｜>'
    suffix: "\n"
  arguments_marker:
    prefix: "```json\n"
    suffix: "\n```"

# Qwen3-Coder: XML wrapper with per-argument <parameter=KEY>VALUE</parameter> pairs
tool_call_parser:
  start_tag: '<tool_call>'
  end_tag:   '</tool_call>'
  format:    xml
  name_marker:
    prefix: '<function='
    suffix: '>'
  arguments_marker:
    key_prefix: '<parameter='
    key_suffix: '>'
    value_end:  '</parameter>'
```

Malformed bodies (invalid JSON, missing keys, unterminated pythonic call, unterminated XML parameter) are preserved as literal `text` blocks so a single bad output cannot swallow the rest of the response. For a full field reference see [Compose reference → components → model](../reference/compose/components/model.md).

### 10.3.3 text-to-text

Runs seq2seq (encoder-decoder) transforms such as translation, summarization, and paraphrasing.

```yaml
# Translation (Helsinki-NLP)
component:
  type: model
  task: text-to-text
  driver: huggingface
  model: Helsinki-NLP/opus-mt-en-fr
  action:
    text: ${input.text as text}
```

```yaml
# Summarization (BART)
component:
  type: model
  task: text-to-text
  driver: huggingface
  architecture: bart
  model: facebook/bart-large-cnn
  action:
    text: ${input.document as text}
    params:
      max_output_length: 150
```

```yaml
# T5-family (requires task prefix in the input text)
component:
  type: model
  task: text-to-text
  driver: huggingface
  architecture: t5
  model: t5-base
  action:
    text: "summarize: ${input.document}"
```

**Supported architectures:**
- `auto` (default): Automatically inferred from the model
- `bart`: BART-family encoder-decoder models
- `t5`: T5-family models (require task prefixes in the input text)

### 10.3.4 text-classification

Classifies text into categories.

```yaml
component:
  type: model
  task: text-classification
  model: distilbert-base-uncased-finetuned-sst-2-english
  action:
    text: ${input.text as text}
    output:
      label: ${result.label}
      score: ${result.score}
```

### 10.3.5 text-embedding

Converts text into high-dimensional vectors.

```yaml
component:
  type: model
  task: text-embedding
  model: sentence-transformers/all-MiniLM-L6-v2
  action:
    text: ${input.text as text}
    output:
      embedding: ${result.embedding}
```

Usage example (RAG system):
```yaml
workflow:
  title: Document Search
  jobs:
    - id: embed-query
      component: embedder
      input:
        text: ${input.query}
      output:
        query_vector: ${result.embedding}

    - id: search
      component: vector-store
      action: search
      input:
        vector: ${jobs.embed-query.output.query_vector}
        top_k: 5
```

### 10.3.6 text-reranking

Scores each (query, document) pair with a cross-encoder and returns the documents ordered by relevance. This is the second stage of a typical retrieval pipeline: a vector store fetches a broad candidate set, then a reranker refines the top results.

```yaml
component:
  type: model
  task: text-reranking
  model: BAAI/bge-reranker-v2-m3
  action:
    query: ${input.query}
    documents: ${input.candidates}
    top_k: 5
```

**Key parameters:**
- `query`: Query string. Pass a list to run several independent reranking jobs at once.
- `documents`: Candidate documents. Strings, or objects paired with `document_field: <field>`.
- `top_k`: Keep only the top K results per query.
- `score_threshold`: Drop results below this score.
- `return_documents`: When `false`, results contain only `index` and `score`.
- `batch_size` (default `32`): Pairs scored per forward pass within one query's candidate list. Lower it on long documents or small GPUs — attention memory grows as `O(batch_size × length²)`. Unlike most tasks, this does not group multiple reranking jobs together; each (query, candidates) call is processed on its own.

Usage example (RAG rerank stage):
```yaml
workflow:
  title: Reranked Document Search
  jobs:
    - id: embed-query
      component: embedder
      input:
        text: ${input.query}

    - id: retrieve
      component: vector-store
      action: search
      input:
        vector: ${jobs.embed-query.output}
        top_k: 50

    - id: rerank
      component: reranker
      input:
        query: ${input.query}
        candidates: ${jobs.retrieve.output}
        document_field: text
        top_k: 5
```

### 10.3.7 typed-decision

Returns a typed answer per question from a caller-supplied schema, plus per-candidate probabilities. The scorer reads answer-token logits directly, so outputs are guaranteed to be one of the allowed values — no free-form generation, no JSON parsing.

**Question types** (per entry in `schema`):
- `noul` — yes/no. Optional `criteria: {true?: ..., false?: ...}` refines the two option texts.
- `choice` — pick one of N named options. `criteria` is a map of `{name: description}`.
- `score` — rate on an ordinal scale. `criteria` is a list of level descriptions, index 0 first. The result is an **expected level** (float) averaged over the softmax across levels.

Four families are supported (`driver: custom` for all). Pick one per component; run more than one component if you need to combine them.

```yaml
component:
  type: model
  task: typed-decision
  driver: custom
  family: laya                          # 'laya' | 'kev' | 'nimble' | 'clef'
  preset: multilingual                  # laya-only, optional: 'english' | 'multilingual' | 'typed-decisions'
  action:
    text: ${input.text}
    schema: ${input.schema}
    return_probabilities: true
```

**Key parameters:**
- `text`: Unstructured text the scorer judges. Pass a list to score many inputs in one call.
- `schema`: Map of question id to a question spec. Each spec has `type: noul | choice | score`, `instructions`, and (except for `noul`) `criteria`.
- `return_probabilities`: Include per-candidate scores per question in `fields[qid].scores`.
- `return_logits`: Include raw pre-softmax logits per question (`nimble` and `clef` surface logits at the API level).

**Result shape**: `{ decision: { qid: value }, fields?: { qid: { scores: {...} } } }`. `noul` resolves to a boolean, `choice` to the winning option name, `score` to the expected level.

**Families:**

- `laya` (Convai Innovations, [example](../../examples/model-tasks/typed-decision-laya)) — non-autoregressive ModernBERT/mmBERT-based scorer with an RLCD-trained decision head. The upstream `convaiinnovations/laya` repo bundles three checkpoints as subfolders; `preset` picks which one to load — `english` (ModernBERT-large, 512-token context, repo root), `multilingual` (mmBERT-base, 100+ languages, up to 1024 tokens — extendable to 8192 via `max_seq_length`), or `typed-decisions` (fine-tuned on the four typed-decisions workflows). Point `model` at a standalone checkpoint to use your own weights and leave `preset` unset; omit both to fall back to the bundle repo with `preset: multilingual`. Runs on CUDA, MPS (Apple Silicon), or CPU. Enable `fast: true` on Linux+x86_64 for the TileLang fused CUDA kernels.
- `kev` (Jared Palmer, [example](../../examples/model-tasks/typed-decision-kev)) — a bundle of a LoRA adapter, pointer scoring head, and metadata on top of a frozen Qwen3.5 base (base model id is read from the checkpoint's `head.pt`, no manual override needed). Sizes: 0.8B / 4B / 9B. Backend auto-selects MLX on Apple Silicon and Torch on CUDA/CPU; `max_state_length` and `max_branch_length` cap the shared state and per-question branches independently.
- `nimble` (Bespoke Labs, [example](../../examples/model-tasks/typed-decision-nimble)) — a LoRA adapter merged onto a base model (Qwen/Qwen3.5-9B by default) on first startup; the merged snapshot is cached. Requires MLX on Apple Silicon or a BF16-capable NVIDIA GPU on Linux; the driver picks the backend automatically.
- `clef` (Cloudflare, [example](../../examples/model-tasks/typed-decision-clef)) — a 27B multimodal joint-schema decision model built on Qwen3.8-27B. Ships the `joint_schema_model` module inside the HF repo; the driver puts the snapshot on `sys.path` and loads via `load_release_model`. Also accepts images and video frames alongside the text state. BF16 inference needs ~55 GB VRAM; set `device: cuda | mps | cpu` to pin placement or leave at `auto` for device-map offload.

### 10.3.8 image-to-text

Analyzes images and generates text. Two drivers are available:

- `huggingface` (default): generative captioning / description with BLIP, GIT, Pix2Struct, Donut, Kosmos-2, etc.
- `custom`: specialized non-generative models selected via `family`. Currently supports `rapidocr` for OCR.

**Captioning with HuggingFace:**

```yaml
component:
  type: model
  task: image-to-text
  model: Salesforce/blip-image-captioning-large
  architecture: blip
  action:
    image: ${input.image as image}
    prompt: ${input.prompt as text}
```

**Supported architectures (HuggingFace):**
- `blip`, `blip2`: Image captioning
- `git`: Generative Image-to-Text
- `pix2struct`: Document / UI understanding
- `donut`: Document understanding transformer
- `kosmos2`: Grounded multimodal LM

**OCR with RapidOCR:**

```yaml
component:
  type: model
  task: image-to-text
  driver: custom
  family: rapidocr
  model: v6-small   # pick based on language — see matrix below
  language: en      # ISO 639-1 / BCP 47 code
  action:
    image: ${input.image as image}
    output:
      text: ${result}
```

`model` names the PP-OCR variant (version + size), which in turn constrains the languages that engine ships:

| Model | Languages |
|-------|-----------|
| `v6-small` (default), `v6-tiny`, `v6-medium` | `en`, `zh`, `zh-CN` |
| `v5-mobile` | `en`, `zh`, `zh-CN`, `ko` |
| `v5-server` | `zh`, `zh-CN` only |
| `v4-mobile` | `en`, `zh`, `zh-CN`, `ja`, `ko` |
| `v4-server` | `zh`, `zh-CN` only |

The `*-server` models ship Chinese recognizers only; use the matching `*-mobile` model for every other language.

By default RapidOCR returns the joined recognized text as a plain string, matching the HuggingFace caption shape. Set `return_polygons: true` to get a `{text, polygons: [{text, polygon, score}], width, height}` object instead — the `polygon` list uses `{x, y}` points and can be fed straight into the [`image-drawing`](../reference/compose/components/image-drawing.md) component's `points` field for overlay rendering.

### 10.3.9 image-embedding

Encodes images into fixed-size vectors for visual similarity, dedup, and retrieval.

```yaml
component:
  type: model
  task: image-embedding
  driver: huggingface
  architecture: clip
  model: openai/clip-vit-base-patch32
  action:
    image: ${input.image as image}
    batch_size: 16
    params:
      normalize: true
```

**Supported architectures:**
- `clip`: OpenAI CLIP — image encoder via `get_image_features`
- `siglip`: Google SigLIP — image encoder via `get_image_features`
- `dinov2`: Meta DINOv2 — self-supervised encoder, pooled via `params.pooling`
- `auto`: `AutoModel` fall-through — uses `get_image_features` if the loaded model exposes it, otherwise pools `last_hidden_state`

CLIP and SigLIP have built-in poolers so `params.pooling` is ignored for them. For DINOv2 (and `auto` when the loaded model has no projection head), `params.pooling` chooses among `cls` (default), `mean`, or `max`.

Result: single vector per image (`List[float]`); with a list input, a list of vectors; with an async stream input, an async iterator of vectors.

### 10.3.10 image-text-scoring

Scores the semantic alignment between images and captions — a dense cosine similarity rather than an embedding. Use this for CLIPScore-style quality gates on generated images, caption ranking, or zero-shot classification by scoring one image against several candidate captions.

```yaml
component:
  type: model
  task: image-text-scoring
  driver: huggingface
  architecture: clip
  model: openai/clip-vit-base-patch32
  action:
    image: ${input.image as image}
    text: ${input.prompt}
```

**Supported architectures:**
- `clip`: OpenAI CLIP — joint image/text projections with logit-scale softmax
- `siglip`: Google SigLIP — same shape as CLIP; pair with its own tokenizer/processor

**Scoring modes (resolved from input lengths):**
- `pairwise` — `len(image) == len(text)`. One cosine per pair (scalar when both are 1).
- `texts_to_image` — one image × N captions. Cosines across the text axis; `softmax` ranks the captions.
- `images_to_text` — N images × one caption. Cosines across the image axis; `softmax` ranks the images.

Mismatched lengths raise an error. Enable `params.return_logit` for the pre-softmax logit (cosine × logit_scale); `params.return_softmax` (on by default) adds probabilities whenever the job has two or more pairs. In the broadcast modes softmax is always normalized along the many-axis.

Result: each scoring job returns an `ImageTextScore` dict with at least a `cosine` field. For list/stream input, the outer shape mirrors the input: one result per job.

### 10.3.11 video-embedding

Encodes a sequence of video frames into a single fixed-size vector, suitable for semantic video search, dedup, or clustering. Pair with `video-frame-extractor` to sample frames from a source video first.

```yaml
component:
  id: video-embed
  type: model
  task: video-embedding
  driver: huggingface
  architecture: xclip
  model: microsoft/xclip-base-patch32
  action:
    frames: ${input.frames}
    params:
      normalize: true
    output: ${result}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `frames` | image / list | **required** | Frames for one video, a list of frames, a list of per-video frame batches, or a stream of batches |
| `batch_size` | int | `1` | Number of videos processed per batch |
| `params.normalize` | bool | `true` | L2-normalize the output vector |

**Supported architectures:**
- `xclip`: Microsoft X-CLIP (video-text contrastive; e.g., `microsoft/xclip-base-patch32`).
- `videomae`: VideoMAE masked autoencoder (e.g., `MCG-NJU/videomae-base`).
- `auto`: infers from the loaded model config.

Result shape:

```json
[0.021, -0.114, 0.087, ...]
```

Typical pipeline: `video-frame-extractor` → `video-embedding` → `vector-store` for retrieval.

### 10.3.12 video-text-scoring

Scores the semantic alignment between a video (frame sequence) and one or more captions. X-CLIP's forward conditions its text embeddings on the video, so the scores are **not reproducible** by embedding the two sides separately — this task calls the full forward directly. Use it for text-to-video quality gates, zero-shot video classification, or video retrieval ranking.

```yaml
component:
  type: model
  task: video-text-scoring
  driver: huggingface
  architecture: xclip
  model: microsoft/xclip-base-patch32
  action:
    frames: ${input.frames}
    text: ${input.prompt}
```

**Supported architecture:**
- `xclip`: Microsoft X-CLIP — video-text contrastive with per-video-conditioned text embeddings.

**Scoring modes (resolved from input lengths):**
- `pairwise` — `N videos == K texts`. One cosine per pair (scalar for the single-pair case).
- `texts_to_video` — one video × N captions. Cosines across the text axis; `softmax` ranks the captions.
- `videos_to_text` — N videos × one caption. Cosines across the video axis; `softmax` ranks the videos.

**Input shape:**
- Flat frame list → one video in this job.
- Nested frame lists → N videos packed into one job (one X-CLIP forward over the full N × K cross matrix).
- Async stream of frame batches → one scoring job per tick.

Collect-mode (flat or nested) always produces exactly one result because every video on the input is packed into a single forward. Enable `params.return_logit` for the pre-softmax logit; `params.return_softmax` (on by default) adds probabilities whenever the job has two or more pairs; softmax is normalized along the many-axis.

Result: each scoring job returns a `VideoTextScore` dict with at least a `cosine` field.

Typical pipeline: `video-frame-extractor` upstream to sample frames from a source video, then feed the frames into `video-text-scoring` with a prompt or candidate caption list.

### 10.3.13 image-generation

Generates images from text prompts.

```yaml
component:
  type: model
  task: image-generation
  architecture: flux
  model: black-forest-labs/FLUX.1-dev
  action:
    prompt: ${input.prompt as text}
    width: 1024
    height: 1024
    params:
      inference_steps: 50
```

**Supported architectures:**
- `sdxl`: Stable Diffusion XL
- `flux`: FLUX model
- `hunyuan-image`: HunyuanImage
- `qwen-image`: Qwen-Image (2.1 unified text-to-image)
- `qwen-image-edit`: Qwen-Image-Edit (instruction-based editing, 1-3 reference images)

**VAE tiling:** the `huggingface` driver decodes the whole latent at once by default. If you run out of VRAM at high resolutions, set `vae_tiling: true` on the component to decode in tiles; this saves VRAM on smaller GPUs but can leave faint vertical or horizontal seams at tile boundaries.

**ControlNet conditioning** (`huggingface` only, `sdxl` / `flux` architectures): attach one or more ControlNet models to the component to condition generation on structural references (pose, depth, canny, segmentation, …). Each ControlNet is loaded alongside the base pipeline, and at action time you supply one condition image per ControlNet via `control_image`. Count must match. SDXL uses `diffusers.ControlNetModel`; Flux uses `diffusers.FluxControlNetModel`.

```yaml
# Single ControlNet (SDXL + canny)
component:
  type: model
  task: image-generation
  architecture: sdxl
  model: stabilityai/stable-diffusion-xl-base-1.0
  controlnet: diffusers/controlnet-canny-sdxl-1.0  # shorthand for { model: ... }
  action:
    prompt: ${input.prompt as text}
    control_image: ${input.canny as image}
    params:
      controlnet_conditioning_scale: 0.8
```

```yaml
# Multi-ControlNet (SDXL + canny + depth)
component:
  type: model
  task: image-generation
  architecture: sdxl
  model: stabilityai/stable-diffusion-xl-base-1.0
  controlnet:
    - diffusers/controlnet-canny-sdxl-1.0
    - diffusers/controlnet-depth-sdxl-1.0
  action:
    prompt: ${input.prompt as text}
    control_image:
      - ${input.canny as image}
      - ${input.depth as image}
    params:
      controlnet_conditioning_scale: [ 0.8, 0.5 ]
      control_guidance_start: [ 0.0, 0.0 ]
      control_guidance_end:   [ 1.0, 0.8 ]
```

The `method: inpaint` variant works the same way — the base image goes through `image` / `mask_image`, and ControlNet conditions through `control_image`. ControlNet is currently rejected for `hunyuan-image`, `qwen-image`, and `qwen-image-edit` architectures (diffusers lacks matching ControlNet pipelines there).

### 10.3.14 image-upscaling

Enhances image resolution.

```yaml
component:
  type: model
  task: image-upscaling
  architecture: real-esrgan
  model: RealESRGAN_x4plus
  action:
    image: ${input.image as image}
    params:
      scale: 4
```

**Supported architectures:**
- `real-esrgan`: Real-ESRGAN
- `esrgan`: ESRGAN
- `swinir`: SwinIR
- `ldsr`: Latent Diffusion Super Resolution
- `hat`: HAT (Hybrid Attention Transformer) — ONNX-only, torch-free; scale and tile size are read from the ONNX graph itself. Example repo: `MahoCommerce/Real_HAT_GAN_sharper-ONNX` (fp32, native 4×). HAT is numerically unstable in fp16 and the Maho export does not run on CoreML — set `device: cpu` on Apple Silicon.

### 10.3.15 text-to-speech

Synthesizes speech audio from text. This task uses `driver: custom` with a `family` field to pick the model family and a `method` field on the action to choose the generation method. Eight families are supported: `qwen`, `kokoro`, `chatterbox`, `luxtts`, `tada`, `cosyvoice`, `fireredtts3`, `supertonic`.

**Available methods:**

| Method | Description |
|--------|-------------|
| `generate` | Synthesize with a preset voice, optionally with style controls |
| `clone` | Clone a voice from a reference audio clip |
| `design` | Create a new voice from a natural-language description |
| `edit` | Edit existing audio (content, speed, pitch, volume) |

Not every family implements every method — see the family sections below and the [reference matrix](../reference/compose/components/model.md#text-to-speech).

**Common action fields (all families):**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `method` | string | **required** | Generation method: `generate`, `clone`, `design`, `edit` |
| `text` | string/array | **required** | Text (or list of texts) to synthesize; ignored by `edit` |
| `language` | string | `null` | Language of the text; used by families that condition on language |
| `seed` | int | `null` | Random seed for reproducible generation; ignored by drivers without seed control |
| `batch_size` | int | `1` | Number of input texts processed per batch |

#### Family: `qwen`

Alibaba Qwen3-TTS. All three methods are available; pick the checkpoint that matches the method.

Suggested checkpoints:

| Model | Method | Description |
|-------|--------|-------------|
| `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` | `generate` | Built-in voices with style control |
| `Qwen/Qwen3-TTS-12Hz-1.7B-Base` | `clone` | Voice cloning from reference audio |
| `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` | `design` | Voice design from a description |

`generate` — pick a built-in voice and optionally add style instructions:

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: qwen
  model: Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice
  device: cuda:0
  action:
    method: generate
    text: ${input.text as text}
    voice: ${input.voice | vivian}
    instructions: ${input.instructions | ""}
```

`clone` — reproduce a target voice from a short reference clip:

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: qwen
  model: Qwen/Qwen3-TTS-12Hz-1.7B-Base
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    reference_text: ${input.reference_text as text}
    seed: ${input.seed | null}
    temperature: 0.7
    max_output_length: 2048
```

Set `seed` to make a clone reproducible, `temperature` (and `subtalker_temperature`) to steer sampling variation, and `max_output_length` to cap generation so a run that never emits EOS can't stall. All four are optional — leave them unset to use the checkpoint's configured defaults.

`design` — describe the voice you want in natural language:

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: qwen
  model: Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign
  device: cuda:0
  action:
    method: design
    text: ${input.text as text}
    instructions: ${input.instructions as text}
```

Languages: English, Chinese, Japanese, Korean, German, French, Russian, Portuguese, Spanish, Italian — resolved from the ISO 639-1 prefix of `language` (e.g. `ko`, `zh-CN`).

#### Family: `kokoro`

Kokoro TTS. Lightweight, preset-voice synthesis; `generate` only.

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: kokoro
  model: hexgrad/Kokoro-82M
  device: cuda:0
  action:
    method: generate
    text: ${input.text as text}
    voice: ${input.voice | af_heart}
    speed: ${input.speed | 1.0}
```

Voice IDs follow the Kokoro `<language><gender>_<name>` convention (e.g. `af_heart`, `af_bella`, `am_michael`, `bf_emma`). Languages: American English, British English, Japanese, Mandarin Chinese, Spanish, French, Hindi, Italian, Brazilian Portuguese. Output sample rate: 24 kHz.

#### Family: `chatterbox`

Resemble AI Chatterbox. Preset synthesis and zero-shot cloning with expressive controls (`exaggeration`, `cfg_weight`, `temperature`).

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: chatterbox
  model: ResembleAI/chatterbox
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    exaggeration: 0.6
    cfg_weight: 0.5
    temperature: 0.8
```

For preset synthesis, switch `method` to `generate` and drop `reference_audio`. Recommended reference length: 5 seconds or more.

#### Family: `luxtts`

LuxTTS. Zero-shot cloning with fine-grained flow-matching controls; `clone` only.

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: luxtts
  model: BeaverAI/luxtts-v1
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    num_steps: 4
    guidance_scale: 3.0
    speed: 1.0
```

Trade quality for speed via `num_steps` (default `4`) and `guidance_scale` (default `3.0`). Output sample rate: 48 kHz. On CPU, thread count is auto-clamped.

#### Family: `tada`

Hume TADA. Zero-shot cloning; `clone` only. If you omit `reference_text`, TADA uses its built-in ASR to transcribe the reference clip — English only.

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: tada
  model:
    repository: HumeAI/tada-v0.1
    allow_patterns: ["*.safetensors", "*.json", "*.txt", "*.bin", "*.model"]
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    reference_text: ${input.reference_text | ""}
```

The tokenizer defaults to the ungated `unsloth/Llama-3.2-1B` mirror; override with the component-level `tokenizer` field if needed. Output sample rate: 24 kHz. MPS falls back to CPU because of flow-matching instability on Apple Silicon.

#### Family: `cosyvoice`

FunAudioLLM CosyVoice / CosyVoice2 / CosyVoice3. The AutoModel factory picks the right version by inspecting `cosyvoice{,2,3}.yaml` inside the model directory.

The runtime downloads and installs the upstream `cosyvoice` and `matcha` packages from GitHub on first startup (pinned commits). No `git` CLI is required, but the first run may take a while.

`generate` — use a built-in speaker on `CosyVoice-300M-SFT`, or a pre-registered zero-shot speaker on v2/v3:

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: cosyvoice
  model: FunAudioLLM/CosyVoice-300M-SFT
  device: cuda:0
  action:
    method: generate
    text: ${input.text as text}
    voice: ${input.voice}
```

`clone` — with a transcript uses zero-shot, without one uses cross-lingual (any language reference):

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: cosyvoice
  model: FunAudioLLM/CosyVoice2-0.5B
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    reference_text: ${input.reference_text | ""}
```

`design` — instruction-guided voice design (CosyVoice2/3 only):

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: cosyvoice
  model: FunAudioLLM/CosyVoice2-0.5B
  device: cuda:0
  action:
    method: design
    text: ${input.text as text}
    instructions: ${input.instructions as text}
    reference_audio: ${input.reference_audio as audio}
```

CUDA-only acceleration flags: `load_jit`, `load_trt`, `load_vllm`, `fp16`. All are silently ignored on CPU.

#### Family: `fireredtts3`

FireRedTeam FireRedTTS3. Two presets share the family:

- `preset: base` — cloning only, with language conditioning.
- `preset: instruct` — cloning plus voice design and audio editing.

The runtime downloads and installs the upstream `fireredtts3` package from GitHub on first startup (pinned commit).

`clone` on the `base` preset:

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: fireredtts3
  preset: base
  model: FireRedTeam/FireRedTTS3
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    reference_text: ${input.reference_text | ""}
    language: ${input.language | en}
```

`design` on the `instruct` preset — describe the target voice:

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: fireredtts3
  preset: instruct
  model: FireRedTeam/FireRedTTS3-Instruct
  device: cuda:0
  action:
    method: design
    text: ${input.text as text}
    instructions: ${input.instructions as text}
```

`edit` on the `instruct` preset — the `text` field is ignored; the instruction alone rewrites the audio:

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: fireredtts3
  preset: instruct
  model: FireRedTeam/FireRedTTS3-Instruct
  device: cuda:0
  action:
    method: edit
    reference_audio: ${input.reference_audio as audio}
    instructions: ${input.instructions as text}
    mode: ${input.mode | semantic}
```

Edit modes: `semantic` for free-form content edits, `acoustic` for template instructions like `adjust the speed to 1.2`. Output sample rate: 24 kHz for both presets. Calling `design`/`edit` on the `base` preset raises a runtime error.

#### Family: `supertonic`

Supertone Supertonic 3. On-device multilingual synthesis via ONNX Runtime (CPU-first; no CUDA/MPS code paths). `generate` only, with 10 built-in voice styles and 31 native language codes plus an `na` fallback for anything else.

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: supertonic
  model:
    repository: supertone-oss-archive/supertonic-3
    revision: aafc6e32416a594460b32413efc49d7fe4ce6d46
  device: cpu
  action:
    method: generate
    text: ${input.text as text}
    voice: ${input.voice | F1}
    language: ${input.language | en}
    speed: ${input.speed | 1.05}
```

Built-in voices: `M1`-`M5` (male) and `F1`-`F5` (female). Any `voice` value containing a path separator or ending in `.json` is loaded as a Voice Builder export instead. Supported languages: Arabic, Bulgarian, Croatian, Czech, Danish, Dutch, English, Estonian, Finnish, French, German, Greek, Hindi, Hungarian, Indonesian, Italian, Japanese, Korean, Latvian, Lithuanian, Polish, Portuguese, Romanian, Russian, Slovak, Slovenian, Spanish, Swedish, Turkish, Ukrainian, Vietnamese. Any code outside this set is remapped to `na` so inference still runs. Optional action fields: `speed` (0.7-2.0), `total_steps` (5-12, default 8), `max_chunk_length`, `silence_duration`. Output sample rate: 44.1 kHz, 16-bit mono.

### 10.3.16 speech-to-text

Transcribes audio into text, optionally with per-segment or per-word timestamps. Supports the HuggingFace transformers backend (Whisper family) and several `custom` families (faster-whisper, crisper-whisper, fun-asr, vibevoice, tiny-asr).

```yaml
component:
  id: transcriber
  type: model
  task: speech-to-text
  driver: custom
  family: faster-whisper
  model:
    provider: huggingface
    repository: Systran/faster-whisper-large-v3
  compute_type: float16
  action:
    audio: ${input.audio as audio}
    language: en
    return_timestamps: true
    timestamp_level: word
    output: ${result as json}
```

**Common action fields:**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `audio` | audio | **required** | Input audio file, list of audios, or async stream |
| `language` | string | `null` | Language code (`en`, `ko`, ...); unset triggers auto-detection where supported |
| `return_timestamps` | bool | `false` | Include per-segment timestamps in the result |
| `timestamp_level` | string | `segment` | `segment` or `word`; word-level requires backend support |
| `time_offset` | time / list | `null` | Offset added to each segment's timestamps; scalars broadcast, lists pair per audio |
| `batch_size` | int | `1` | Number of audios processed per batch |
| `streaming` | bool | `false` | Emit transcribed chunks incrementally |

Family-specific action fields include Whisper-style decoding params (`num_beams`, `temperature`, `no_speech_threshold`, ...) for `faster-whisper` and the HuggingFace `whisper` driver, style/hotword controls (`mode`, `hotwords`, `longform_strategy`, ...) for `crisper-whisper`, and sampling / beam / context knobs (`temperature`, `top_p`, `num_beams`, `context_info`) for `vibevoice`. Fun-ASR configures VAD and punctuation on the component (`voice_activity_detection`, `punctuation`). TinyASR exposes no per-call decoding knobs — the language pack (`pack`) and CPU thread count (`threads`) are fixed on the component and `span` is not supported.

Plain-text mode (default) returns a string per input; timestamped mode returns a list of `{ text, start_time, end_time }` segments, with an added `words` array when `timestamp_level: word`.

```json
[
  {
    "text": "Hello world",
    "start_time": 0.12,
    "end_time": 1.03,
    "words": [
      { "text": "Hello", "start_time": 0.12, "end_time": 0.44 },
      { "text": "world", "start_time": 0.46, "end_time": 1.03 }
    ]
  }
]
```

With `streaming: true`, Whisper-family backends stream token-level chunks as decoding proceeds — plain text chunks when `return_timestamps: false`, segment dicts carrying `"type": "segment"` when timestamps are on. VibeVoice streaming checkpoints stream per-chunk transcript text; offline checkpoints re-emit the collected segments one by one (each with `"type": "segment"`), or yield the whole transcript as a single string chunk when timestamps are off.

#### Supported families

| Family | Backend | Notes |
|--------|---------|-------|
| `faster-whisper` | [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | CTranslate2 Whisper runtime; beam search, VAD, chunked long-form |
| `crisper-whisper` | [nyralabs/crisperwhisper](https://pypi.org/project/crisperwhisper/) | Word-precise Whisper variant. Picks `ct2` fork when available, else `transformers`. Size shorthands (`large`, `turbo`, `medium`, `small`, and `*_pro`) resolve to `nyralabs/CrisperWhisper2.0_<size>` |
| `fun-asr` | [FunAudioLLM/FunASR](https://github.com/modelscope/FunASR) | Chinese-first multi-language ASR with optional VAD and punctuation stages. Default model: `FunAudioLLM/Fun-ASR-MLT-Nano-2512` |
| `vibevoice` | [microsoft/VibeVoice](https://github.com/microsoft/VibeVoice) | Streaming and offline ASR checkpoints. Default: `microsoft/VibeVoice-ASR-Streaming-1.5B`. Language is auto-detected across 10 languages |
| `tiny-asr` | [TelegramMessenger/TinyASR](https://huggingface.co/TelegramMessenger/TinyASR) | INT4 Zipformer ASR; CPU-only, 30–38 MiB per pack, 74+ languages. `pack` selects the language pack (e.g. `ko`, `en-ru-uk`) or a local `.tzf.gz`. Built-in VAD, language ID, punctuation, and word timestamps |

The HuggingFace `whisper` driver runs stock Whisper checkpoints via `transformers`; use it when you need the transformers ecosystem (LoRA adapters, quantization) rather than the CT2-backed `faster-whisper` fast path.

### 10.3.17 speaker-diarization

Segments an audio file by speaker and returns per-speaker turns with start/end times and a speaker label. Runs the `pyannote.audio` speaker-diarization pipeline.

```yaml
component:
  id: diarizer
  type: model
  task: speaker-diarization
  driver: custom
  family: pyannote
  model:
    provider: huggingface
    repository: pyannote/speaker-diarization-3.1
    token: ${env.HUGGINGFACE_TOKEN}
  action:
    audio: ${input.audio as audio}
    min_speaker_count: 2
    max_speaker_count: 4
    params:
      min_segment_duration: 250ms
      merge_gap: 500ms
    output: ${result as json}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `audio` | audio | **required** | Input audio file, list of audios, or async stream |
| `speaker_count` | int | `null` | Exact speaker count when known |
| `min_speaker_count` | int | `null` | Lower bound on the number of speakers considered |
| `max_speaker_count` | int | `null` | Upper bound on the number of speakers considered |
| `batch_size` | int | `1` | Number of audios processed per batch |
| `streaming` | bool | `false` | Emit turns as an async iterator (fake stream: pipeline needs the whole audio first) |
| `params.min_segment_duration` | duration | `"0s"` | Discard turns shorter than this |
| `params.merge_gap` | duration | `"0s"` | Merge adjacent same-speaker turns within this gap |

Duration fields accept values like `"250ms"`, `"0.5s"`, or bare numeric seconds.

Result shape (per-audio dict wrapping a `segments` array sorted by `start_time`):

```json
{
  "segments": [
    { "speaker": "SPEAKER_00", "start_time": 0.48,  "end_time": 3.72,  "confidence": 1.0 },
    { "speaker": "SPEAKER_01", "start_time": 3.90,  "end_time": 7.16,  "confidence": 1.0 },
    { "speaker": "SPEAKER_00", "start_time": 7.44,  "end_time": 12.02, "confidence": 1.0 }
  ]
}
```

`confidence` is reported as `1.0` — pyannote does not expose per-turn confidence. Pyannote diarization is not truly streamable: with `streaming: true` the same turns are re-emitted one-by-one to preserve the `AsyncIterator` contract, and each chunk carries `"type": "segment"` alongside the segment fields.

The default `pyannote/speaker-diarization-3.1` checkpoint is gated on HuggingFace. Accept the license and pass an access token via `model.token` (or `${env.HUGGINGFACE_TOKEN}`).

#### Supported families

| Family | Backend | Notes |
|--------|---------|-------|
| `pyannote` | [pyannote/pyannote-audio](https://github.com/pyannote/pyannote-audio) | Runs any `pyannote.audio` diarization pipeline; requires accepting the HuggingFace license |

### 10.3.18 voice-activity-detection

Detects speech segments in an audio file and returns their start/end timestamps with a confidence score. Silent regions are omitted from the result. Commonly used as a pre-processing step before speech-to-text to skip silence and reduce hallucinations.

```yaml
component:
  type: model
  task: voice-activity-detection
  driver: custom
  family: silero
  device: cpu
  action:
    audio: ${input.audio as audio}
    sample_rate: 16000
    params:
      threshold: 0.5
      min_speech_duration: 250ms
      min_silence_duration: 500ms
      speech_padding_time: 100ms
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `sample_rate` | int | `16000` | Target sample rate (16000 or 8000); input is resampled if needed |
| `threshold` | float | `0.5` | Speech probability threshold (0.0 - 1.0); higher = stricter |
| `min_speech_duration` | duration | `250ms` | Discard speech chunks shorter than this |
| `min_silence_duration` | duration | `500ms` | Silence required to split adjacent chunks |
| `speech_padding_time` | duration | `100ms` | Padding added to both sides of each detected chunk |

Duration fields accept values like `"250ms"`, `"0.5s"`, or bare numeric seconds.

Result shape (per-audio dict wrapping a `segments` array; silent regions omitted):

```json
{
  "segments": [
    { "start_time": 0.124, "end_time": 44.58,  "confidence": 0.916 },
    { "start_time": 47.07, "end_time": 150.02, "confidence": 0.937 }
  ]
}
```

With `streaming: true`, per-input results are async iterators that yield one segment chunk at a time as speech regions are confirmed; each chunk carries `"type": "segment"` alongside the segment fields.

#### Supported families

| Family | Backend | Notes |
|--------|---------|-------|
| `silero` | [snakers4/silero-vad](https://github.com/snakers4/silero-vad) (pip) | Lightweight CNN (~1MB); the model ships inside the pip package |

### 10.3.19 face-embedding

Extracts feature vectors from face images.

```yaml
component:
  type: model
  task: face-embedding
  model: buffalo_l
  action:
    image: ${input.image as image}
```

### 10.3.20 face-tracking

Tracks faces across a sequence of video frames. Per-frame detections are grouped into identity tracks — by cosine similarity on the face embedding for the `insightface` family, or by the Ultralytics tracker's persistent `track_id` for the `yolo` family — and consecutive hits for the same identity are merged into timecoded segments.

Pick the family by how you need tracks associated:
- `insightface` — identity embeddings (512-d ArcFace). Correctly re-joins a person after long occlusions / scene cuts / wardrobe changes. Realistic faces only.
- `yolo` — spatial + motion only (ByteTrack / BoT-SORT). No identity concept, but handles anime and illustrated content InsightFace struggles with, and composes cleanly with detailer workflows that need stable per-frame bounding boxes.

```yaml
# InsightFace: identity-aware clustering across occlusions / re-entries
component:
  type: model
  task: face-tracking
  driver: custom
  family: insightface
  model:
    provider: local
    path: ./.models/antelopev2
  action:
    frames: ${input.frames}
    frame_rate: ${input.frame_rate}
    return_track_image: true
    params:
      similarity_threshold: 0.4
      min_frame_count: 2
      merge_gap: 1.0
```

```yaml
# YOLO: anime-friendly, tracker-assigned ids, smoothed bboxes
component:
  type: model
  task: face-tracking
  driver: custom
  family: yolo
  model:
    provider: local
  action:
    frames: ${input.frames}
    frame_rate: ${input.frame_rate}
    return_track_image: true
    params:
      min_confidence: 0.5
      min_frame_count: 2
      merge_gap: 1.0
      bounding_box_smoothing: 0.5
      tracker: bytetrack
```

Accepts a single frame sequence, a list of sequences, or an async stream of frame batches (runs lazily on streamed input without buffering the whole video). `return_track_image` attaches one crop per segment; use `return_detection_image` instead to attach a crop to every per-frame detection — only enable the latter when a downstream step classifies each frame independently, since memory then scales with `frames × faces per frame`. `bounding_box_smoothing` EMA-blends the current bbox with the previous frame's — useful before cropping or compositing on top of the tracked region. See the [Model Component reference](../reference/compose/components/model.md#face-tracking) for the full option list and result shape.

### 10.3.21 active-speaker-detection

Decides which on-screen face is actively speaking at each moment. Pairs the same frames and `frame_rate` passed to a face-tracking component with the source audio and the tracker's per-frame `detections[]`, re-crops each face track for the model, and emits per-track speaking segments. Uses Light-ASD (CVPR 2023, ~1M parameters).

```yaml
component:
  type: model
  task: active-speaker-detection
  driver: custom
  family: light-asd
  action:
    frames: ${input.frames}
    frame_rate: ${input.frame_rate}
    audio: ${input.audio}
    tracks: ${input.tracks}
    return_timeline: true
    params:
      smoothing_window: 0.4s
      threshold: 0.0
```

Reuse the exact `frames` passed to the paired face-tracking component so bounding boxes line up — ASD re-crops each face from these frames in the tracker's coordinate space. `tracks` is the face-tracker's `detections[]` output (set `return_detections: true` on the tracker). Each `speakers[i].track_id` matches the tracker's `track_id`, so joining the two outputs attaches speech turns to identity. See the [Model Component reference](../reference/compose/components/model.md#active-speaker-detection) for the full option list and result shape.

### 10.3.22 face-emotion-classification

Classifies the facial expression in an already-cropped face image, returning the top-1 label plus a per-class probability vector. Chain after `face-detection` or `face-tracking` with a `for-each`. Uses HSEmotion (EfficientNet-B0 on AffectNet 8 classes).

```yaml
component:
  type: model
  task: face-emotion-classification
  driver: custom
  family: hsemotion
  action:
    image: ${input.face_image as image}
    output:
      label: ${result.label}
      scores: ${result.probabilities}
```

Accepts a single face crop, a list of crops, or an async stream of crops. See the [Model Component reference](../reference/compose/components/model.md#face-emotion-classification) for the full option list and result shape.

### 10.3.23 pose-tracking

Tracks people (as poses) across a sequence of video frames. Per-frame pose detections are grouped by the underlying tracker's persistent `track_id`, and consecutive hits are merged into timecoded segments. Uses Ultralytics YOLO-pose.

```yaml
component:
  type: model
  task: pose-tracking
  driver: custom
  family: yolo
  action:
    frames: ${input.frames}
    frame_rate: ${input.frame_rate}
    skeleton_format: openpose
    return_track_image: true
    params:
      min_confidence: 0.5
      min_frame_count: 3
      merge_gap: 0.5
```

Accepts the same input shapes as face-tracking. `return_track_image` attaches one crop per segment; use `return_detection_image` to attach a crop to every per-frame detection (memory scales with `frames × poses per frame`). See the [Model Component reference](../reference/compose/components/model.md#pose-tracking) for the full option list, streaming chunk schema, and result shape.

### 10.3.24 object-tracking

Tracks objects across a sequence of video frames. Per-frame detections are grouped by the tracker's persistent `track_id`, and consecutive hits are merged into timecoded segments with optional interpolation across small gaps. Uses Ultralytics YOLO.

```yaml
component:
  type: model
  task: object-tracking
  driver: custom
  family: yolo
  action:
    frames: ${input.frames}
    frame_rate: ${input.frame_rate}
    labels: [ person, car ]
    return_track_image: true
    params:
      min_confidence: 0.3
      min_frame_count: 3
      merge_gap: 0.5
      tracker: bytetrack
```

Accepts the same input shapes as face-tracking. `return_track_image` attaches one crop per segment; use `return_detection_image` to attach a crop to every per-frame detection (memory scales with `frames × objects per frame`). See the [Model Component reference](../reference/compose/components/model.md#object-tracking) for the full option list, streaming chunk schema, and result shape.

### 10.3.25 object-detection

Detects objects in an image and returns per-object bounding boxes with class labels and confidence scores. Two drivers are available: `custom` with Ultralytics YOLO for closed-vocabulary detection (COCO 80 by default), and `huggingface` with OWLv2 / OWLViT for **open-vocabulary** detection driven by free-text label queries.

**YOLO (closed-vocabulary):**

```yaml
component:
  type: model
  task: object-detection
  driver: custom
  family: yolo
  action:
    image: ${input.image as image}
    labels: [ person, dog ]      # Optional class filter
    return_image: true           # Include a cropped PIL image on each detection
    params:
      min_confidence: 0.4
      crop_margin_ratio: 0.05    # Grow each crop image by 5% on each side (bbox stays raw)
```

**OWLv2 / OWLViT (open-vocabulary):**

```yaml
component:
  type: model
  task: object-detection
  driver: huggingface
  architecture: owlv2        # or: owlvit
  model: google/owlv2-base-patch16-ensemble
  action:
    image: ${input.image as image}
    labels: ${input.labels as list}   # Free-text queries — required
    params:
      min_confidence: 0.1
      iou_threshold: 0.3
```

Any Ultralytics YOLO detection (or segmentation) `.pt` checkpoint works for the `custom` driver. For `huggingface`, use any `Owlv2ForObjectDetection` or `OwlViTForObjectDetection` checkpoint on the Hub; `labels` becomes a required list of free-text queries, and the emitted `label` in the result is the exact query string that matched. See the [Model Component reference](../reference/compose/components/model.md#object-detection) for the full option list and result shape.

### 10.3.26 image-segmentation

Generates per-region binary segmentation masks from an image. Runs in **automatic mode** (masks every distinct region) or **box-prompted mode** (refines masks around user-supplied bounding boxes, e.g. from `object-detection`). Uses Meta's Segment Anything Model (SAM) via Ultralytics.

```yaml
component:
  type: model
  task: image-segmentation
  driver: custom
  family: sam
  action:
    image: ${input.image as image}
    box_prompt: ${input.box_prompt as json}   # Optional; omit for automatic mode
    max_segment_count: 20
    params:
      min_confidence: 0.6
```

Any Ultralytics SAM checkpoint (`sam_b.pt`, `sam2_b.pt`, `mobile_sam.pt`, etc.) is accepted. See the [Model Component reference](../reference/compose/components/model.md#image-segmentation) for the full option list and result shape.

### 10.3.27 text-to-video

Generates a short video clip from a text prompt. Uses `driver: custom` with a `family` field to select the model family and a `preset` field to select the checkpoint variant.

```yaml
component:
  type: model
  task: text-to-video
  driver: custom
  family: wan
  preset: t2v-a14b
  model: Wan-AI/Wan2.2-T2V-A14B
  device: cuda:0
  action:
    prompt: ${input.prompt as text}
    negative_prompt: ${input.negative_prompt | ""}
    width: 1280
    height: 720
    frame_rate: 24
    params:
      num_frames: 81
      inference_steps: 50
      guidance_scale: 5.0
```

**Supported families and presets:**
- `wan`
  - `t2v-a14b` — Wan2.2 T2V 27B (14B active); requires ~80GB+ VRAM.
  - `ti2v-5b` — Wan2.2 hybrid text-and-image-to-video 5B; runs on a single 24GB GPU (RTX 4090).
- `minimax-h3` — MiniMax-H3 Omni-Transformer; generates joint 24 fps video and 32 kHz stereo audio from a text prompt. The checkpoint defaults to `MiniMaxAI/MiniMax-H3` and is loaded through diffusers' `MiniMaxH3ModularPipeline`. The Omni-Transformer is ~33B parameters, so single-GPU hosts need `cpu_offload: true`; H100-class hardware can run without offload.

MiniMax-H3 exposes an attention backend selector on the component:

```yaml
component:
  type: model
  task: text-to-video
  driver: custom
  family: minimax-h3
  backend: sol        # default: torch
  cpu_offload: true
  device: cuda:0
  action:
    prompt: ${input.prompt as text}
    params:
      inference_steps: 50
      guidance_scale: 5.0
      sol_attn:       # only consulted when backend: sol
        tau: 1.0
        thresh_type: diag
        dense_steps: 1
```

- `backend: torch` (default) routes attention through diffusers' standard SDPA / FlashAttention dispatch and runs on any CUDA GPU.
- `backend: sol` installs a Sol-Attn flex_attention processor on the main transformer blocks. Validated on NVIDIA Blackwell consumer SM120 (RTX 5090 / RTX PRO 6000). Non-SM120 hosts fall back to dense attention per call, so the component stays portable; measurable speedup requires SM120.

The result is a single mp4 stream (or a list of mp4 streams for batched prompts); when the family is `minimax-h3` the mp4 carries both video and audio tracks. See the [Model Component reference](../reference/compose/components/model.md#text-to-video) for the full option list.

### 10.3.28 image-to-video

Generates a short video clip that animates an input image, optionally guided by a text prompt.

```yaml
component:
  type: model
  task: image-to-video
  driver: custom
  family: wan
  preset: i2v-a14b
  model: Wan-AI/Wan2.2-I2V-A14B
  device: cuda:0
  action:
    image: ${input.image as image}
    prompt: ${input.prompt | ""}
    frame_rate: 24
    params:
      num_frames: 81
      inference_steps: 40
      guidance_scale: 5.0
```

**Supported families and presets:**
- `wan`
  - `i2v-a14b` — Wan2.2 I2V 27B (14B active); requires ~80GB+ VRAM.
  - `ti2v-5b` — Wan2.2 hybrid text-and-image-to-video 5B; runs on a single 24GB GPU.

`width`/`height` are optional; when omitted, the input image's dimensions are used. The result shape mirrors `text-to-video` (an mp4 stream per input).

### 10.3.29 video-to-video

Transforms an existing video clip. Two driver families are supported:

- **`huggingface` (AnimateDiff)** — restyle the clip with a text prompt while preserving its motion. Backed by HuggingFace diffusers' AnimateDiff pipeline layered on a Stable Diffusion 1.5 checkpoint.
- **`custom` (Wan-Animate)** — drive a reference character with the pose and expression of the input clip.

```yaml
# AnimateDiff — restyle with a prompt while preserving motion
component:
  type: model
  task: video-to-video
  driver: huggingface
  architecture: animatediff
  model:
    provider: huggingface
    repository: SG161222/Realistic_Vision_V5.1_noVAE
  motion_adapter:
    provider: huggingface
    repository: guoyww/animatediff-motion-adapter-v1-5-3
  # Optional IP-Adapter — supply an action-level `reference_image` to steer appearance.
  ip_adapter:
    provider: huggingface
    repository: h94/IP-Adapter
    checkpoint: models/ip-adapter_sd15.bin
  device: cuda
  action:
    video: ${input.video as video}
    prompt: ${input.prompt}
    negative_prompt: ${input.negative_prompt | "bad quality, worst quality, low resolution"}
    reference_image: ${input.reference_image as image?}
    frame_rate: ${input.frame_rate as integer}
    seed: ${input.seed as integer}
    params:
      num_frames: ${input.num_frames as integer}
      inference_steps: ${input.inference_steps as integer | 25}
      guidance_scale: ${input.guidance_scale as number | 7.5}
      denoise_strength: ${input.denoise_strength as number | 0.5}
      ip_adapter_scale: ${input.ip_adapter_scale as number | 0.6}
```

```yaml
# Wan-Animate — drive a reference character with the input clip's motion
component:
  type: model
  task: video-to-video
  driver: custom
  family: wan
  preset: animate-14b
  model: Wan-AI/Wan2.2-Animate-14B
  # Preprocessing checkpoints — pose extraction and person detection are always required.
  pose2d_model: Wan-AI/Wan2.2-Animate-14B/process_checkpoint/pose2d/vitpose_h_wholebody.onnx
  det_model: Wan-AI/Wan2.2-Animate-14B/process_checkpoint/det/yolov10m.onnx
  # Optional — needed only for replacement mode and pose retargeting with image editing.
  sam2_model: Wan-AI/Wan2.2-Animate-14B/process_checkpoint/sam2/sam2_hiera_large.pt
  flux_kontext_model: black-forest-labs/FLUX.1-Kontext-dev
  cpu_offload: false
  device: cuda:0
  action:
    video: ${input.driving_video as video}
    reference_image: ${input.reference_image as image}
    prompt: ${input.prompt | ""}
    params:
      clip_len: 77
      inference_steps: 20
      guidance_scale: 1.0
      resolution_width: 1280
      resolution_height: 720
      preprocess_fps: 30
```

**Supported families / architectures:**

- `huggingface` → `animatediff` — Stable Diffusion 1.5 checkpoint + AnimateDiff motion adapter. Any SD 1.5 fine-tune works as the appearance backbone.
- `custom` → `wan` (`animate-14b`) — Wan2.2 Animate 14B. Requires CUDA.

**AnimateDiff notes:** `num_frames`/`fps` are optional; when omitted, every input frame is consumed and the output inherits the source clip's native fps, so the result preserves the input's playback duration. AnimateDiff was trained on ~16-frame windows, so quality degrades on very long clips — split long inputs into short segments upstream (e.g. with `video-clipper`) and stitch the results downstream. When `reference_image` is supplied, the IP-Adapter transfers colors/textures/subject cues; keep `ip_adapter_scale` around `0.5-0.7`.

**AnimateDiff ControlNet conditioning:** attach one or more ControlNet models to drive AnimateDiff with per-frame structural references (pose, depth, canny, …). The component loads `diffusers.ControlNetModel` instances alongside the base pipeline and swaps in `AnimateDiffVideoToVideoControlNetPipeline`. At action time, `conditioning_frames` takes one frame-sequence reference per ControlNet (same frame count as the input clip after sampling). Count must match the number of ControlNets configured on the component.

```yaml
# AnimateDiff + single ControlNet (openpose)
component:
  type: model
  task: video-to-video
  driver: huggingface
  architecture: animatediff
  model: SG161222/Realistic_Vision_V5.1_noVAE
  motion_adapter: guoyww/animatediff-motion-adapter-v1-5-3
  controlnet: lllyasviel/sd-controlnet-openpose  # shorthand for { model: ... }
  action:
    video: ${input.video as video}
    prompt: ${input.prompt}
    conditioning_frames: ${input.pose_frames}  # ImageArray — one frame per input video frame
    params:
      controlnet_conditioning_scale: 0.8
```

```yaml
# AnimateDiff + multi-ControlNet (openpose + depth)
component:
  type: model
  task: video-to-video
  driver: huggingface
  architecture: animatediff
  model: SG161222/Realistic_Vision_V5.1_noVAE
  motion_adapter: guoyww/animatediff-motion-adapter-v1-5-3
  controlnet:
    - lllyasviel/sd-controlnet-openpose
    - lllyasviel/sd-controlnet-depth
  action:
    video: ${input.video as video}
    prompt: ${input.prompt}
    conditioning_frames:
      - ${input.pose_frames}
      - ${input.depth_frames}
    params:
      controlnet_conditioning_scale: [ 0.8, 0.5 ]
      control_guidance_start: [ 0.0, 0.0 ]
      control_guidance_end:   [ 1.0, 0.8 ]
```

ControlNet can be combined with the IP-Adapter — supply both `reference_image` and `conditioning_frames` in the same action.

**Wan-Animate notes:** `reference_image` is required — it is the target character animated to match the driving clip. The driver runs the Wan preprocessing pipeline (pose extraction, person detection, and — optionally — SAM2 for character replacement and FLUX.1-Kontext for pose retargeting) before the main generation step, so the corresponding checkpoints must be declared on the component. Set `params.replace_flag: true` for character replacement (requires `sam2_model`) or `params.use_flux: true` (with `params.retarget_flag: true`) for editing-based retargeting (requires `flux_kontext_model`). `cpu_offload: true` reduces peak VRAM at the cost of throughput.

The result is an mp4 stream per input (or a list for batched inputs). See the [Model Component reference](../reference/compose/components/model.md#video-to-video) for the full option list.

### 10.3.30 image-to-3d

Produces a 3D asset from one or more images: a textured or rigged mesh (`.glb`), a 3D Gaussian splat (`.ply` / `.splat`, object or scene), or a metric point cloud with cameras. The `family:` discriminator picks which model runs — TencentARC's Pixal3D stack (single / multi-view textured GLB), VAST-AI's AniGen (rigged GLB) and TripoSplat (object 3DGS), speridlabs's Idol (object 3DGS up to 1 M Gaussians), Tencent HY-World 2.0's WorldMirror (multi-view scene gaussians + cameras), Meta's MapAnything (metric point cloud + cameras), and Hi3D v1.0 (coarse-mesh refinement).

```yaml
component:
  type: model
  task: image-to-3d
  driver: custom
  family: pixal3d
  device: cuda
  model:
    provider: huggingface
    repository: TencentARC/Pixal3D
  low_vram: false
  action:
    image: ${input.image as image}
    seed: ${input.seed as integer}
    params:
      texture_size: 4096
      shape_slat_sampling_steps: 12
      tex_slat_sampling_steps: 12
```

For AniGen, pick the SS-Flow and SLAT-Flow variants on the component and toggle which outputs the action returns:

```yaml
component:
  type: model
  task: image-to-3d
  driver: custom
  family: anigen
  device: cuda
  model:
    provider: huggingface
    repository: VAST-AI/AniGen
  ss_variant: solo      # solo (default, accurate geometry), epic, duet
  slat_variant: auto    # auto (default, network picks joint count), control
  action:
    image: ${input.image as image}
    seed: ${input.seed as integer}
    return_mesh: true
    return_skeleton: true
    params:
      ss_steps: 25
      slat_steps: 25
      texture_size: 1024
```

**Supported families and presets:**
- `pixal3d` — TencentARC Pixal3D single-image to textured GLB; `low_vram: true` offloads stages to CPU (~10-12 GB) at the cost of latency, `manual_fov` (radians) overrides the MoGe-based FOV auto-estimate. Returns a single `.glb` stream per input (`model/gltf-binary`). CUDA; ~18 GB VRAM at 1536 resolution, ~10-12 GB with `low_vram: true` at 1024.
- `pixal3d-mv` — Multi-view variant of Pixal3D loaded from the same `TencentARC/Pixal3D` repo via `pipeline_mv.json`. Takes a posed image array plus a per-view `transform_matrix` (frame 0 defines the canonical camera-at-`(0,-d,0)` frame) and fuses them into one `.glb`. Same VRAM envelope as `pixal3d`.
- `anigen` — VAST-AI AniGen single-image to rigged GLB plus skeleton visualization; `slat_variant: control` respects `params.joints_density` (0-4), the default `auto` picks joint count automatically. Returns a dict per input with `mesh` and `skeleton` GLB streams (and `image` when `return_image: true`). CUDA; at least 18 GB VRAM (Linux only; CUDA 11.8 or 12.x).
- `world-mirror` — Tencent HY-World 2.0 feed-forward multi-view reconstruction: one forward pass produces 3D Gaussian splats, point cloud, cameras, depth, and normals. Scene-scale, not object-scale. Takes an **image array** (one rig per request). `precision: bfloat16` recommended on 24 GB consumer GPUs; `disable_heads` frees prediction heads not needed. Returns a dict with `gaussians` / `points` / `cameras` and optional `depth` / `normal` keys gated by `return_*` flags. CUDA; ~20 GB VRAM at bf16.
- `map-anything` — Meta MapAnything feed-forward **metric** 3D reconstruction from a set of unposed images; regresses world-frame pointmaps, intrinsics, cam2world poses, Z-depth, and confidence in one pass. Takes an **image array** (one rig per request). Default `facebook/map-anything-apache` is Apache-2.0; `facebook/map-anything` carries CC-BY-NC-4.0 — set `HF_TOKEN` and accept the model card before switching. Returns a dict with `points` (`.ply`), `cameras` (intrinsics + OpenCV cam2world JSON), and optional `depth` / `confidence` PNG lists gated by `return_*` flags. CUDA; ~12-16 GB VRAM for 4-8 views with `amp_dtype: bf16` and `memory_efficient_inference: true`.
- `hi3d` — Hi3D v1.0 (formerly Sparc3D) **refinement** model: takes a reference image plus a coarse mesh and sharpens it through sparse levels (512 → 1024 → 1536). Wire after another image-to-3d component (`pixal3d`, `anigen`, …) that supplies the mesh input. Returns a refined `.glb` stream. CUDA; ~12-20 GB VRAM depending on `resolution`.
- `triposplat` — VAST-AI single-image to 3D Gaussian splat; Density-Sampled Gaussian representation with a user-chosen count up to 262,144. Writes `.ply` (SparkJS / SuperSplat / Three.js compatible) or `.splat` (compact binary) based on `format:`. BiRefNet background removal is built in. CUDA; ~8-12 GB VRAM at 262k Gaussians.
- `idol` — speridlabs single-image to 3D Gaussian splat; flow-matching DiT + octree + Gaussian decoders with a user-chosen count up to 1,048,576. Writes `.ply`. Two gated image encoders (`image_encoder`, `vae`) route to ungated mirrors via role-based fields; `fast: true` swaps in a fused CUDA kernel path on Ampere+ (`kernels==0.19.0`). CUDA (MPS / CPU also work without `fast`); ~7-8 GB VRAM at 262k Gaussians.

All eight families require `runtime: virtualenv` because each pins its own `torch` / custom-CUDA / HuggingFace dependency set that can collide with the controller's own stack. See the [Model Component reference](../reference/compose/components/model.md#image-to-3d) for the full option list; the task's [`supported-models/image-to-3d.md`](../supported-models/image-to-3d.md) page has a copy-pasteable component snippet per family.

### 10.3.31 model-3d-rigging

Takes an existing 3D mesh (OBJ, FBX, GLB, VRM) and auto-generates a skeleton plus per-vertex skin weights, then merges them back onto the source mesh for a fully rigged GLB. Unlike `image-to-3d` which starts from an image, this task consumes a mesh that already exists. Uses `driver: custom` with a `family` field.

```yaml
component:
  type: model
  task: model-3d-rigging
  driver: custom
  family: unirig
  device: cuda
  # `model` defaults to `VAST-AI/UniRig`; override only for a local mirror.
  runtime: virtualenv
  max_concurrent_count: 1
  action:
    model_3d: ${input.model_3d as model-3d}
    seed: ${input.seed as integer | 12345}
    return_mesh: ${input.return_mesh as boolean | true}
    return_skeleton: ${input.return_skeleton as boolean | false}
    return_skin: ${input.return_skin as boolean | false}
```

**Supported families and presets:**
- `unirig` — VAST-AI's unified auto-rigging (humans, animals, general articulated objects). Requires a CUDA GPU with at least 8 GB VRAM. Linux only; the driver installs `bpy` (headless Blender via PyPI), `open3d`, `python-box`, and `fast-simplification` on first run, so expect a 15-20 minute cold start.

UniRig runs its three-stage pipeline (skeleton prediction → skin-weight prediction → merge) in-process via a Python-level port of the upstream `run.py`; no shell orchestration. `return_mesh: true` (default) returns the merged rigged GLB; `return_skeleton` / `return_skin` additionally surface the stage 1/2 FBXes for debugging. VRM input needs the VRM Blender add-on (not bundled), so stick to OBJ / FBX / GLB for out-of-the-box support. Serialize with `max_concurrent_count: 1`: every request briefly pins `os.chdir` to the bundled UniRig install root so the task YAMLs' relative `configs/*.yaml` references resolve. See the [Model Component reference](../reference/compose/components/model.md#model-3d-rigging) for the full option list.

### 10.3.32 shot-boundary-detection

Detects shot boundaries (hard cuts and transitions) in a video and returns per-shot start/end timecodes and frame indices. Uses a deep learning model to identify precise cut points frame-by-frame. Uses `driver: custom` with a `family` field to select the model family.

```yaml
component:
  id: shot-detector
  type: model
  task: shot-boundary-detection
  driver: custom
  family: transnetv2
  model:
    provider: local
    path: ./models/transnetv2-weights
  max_concurrent_count: 1
  action:
    video: ${input.video as file}
    params:
      threshold: 0.5
    output: ${result as json}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `video` | video | **required** | Input video file, list of videos, or async stream |
| `start_time` | time | `null` | Time in the source at which detection begins (e.g., `00:01:00`, `60s`) |
| `end_time` | time | `null` | Time in the source at which detection stops |
| `batch_size` | int | `1` | Number of videos processed per batch |
| `streaming` | bool | `false` | Emit each detected shot as it is confirmed (per-input stream) |
| `params.threshold` | float | `0.5` | Confidence threshold above which a frame is treated as a shot boundary (0.0 - 1.0); higher = fewer boundaries |

Result shape (per-video dict wrapping a `shots` array):

```json
{
  "shots": [
    {
      "index": 0,
      "start_time": "00:00:00.000",
      "end_time": "00:00:12.345",
      "start_frame": 0,
      "end_frame": 370,
      "duration": "00:00:12.345"
    },
    {
      "index": 1,
      "start_time": "00:00:12.345",
      "end_time": "00:00:28.678",
      "start_frame": 370,
      "end_frame": 860,
      "duration": "00:00:16.333"
    }
  ]
}
```

With `streaming: true`, per-input results are async iterators that yield one shot chunk at a time as boundaries are detected; each chunk carries `"type": "shot"` alongside the shot fields.

#### Supported families

| Family | Backend | Notes |
|--------|---------|-------|
| `transnetv2` | [soCzech/TransNetV2](https://github.com/soCzech/TransNetV2) | Deep learning shot detector; GPU-accelerated (TensorFlow). Point `model.path` at the SavedModel folder containing `saved_model.pb` and `variables/` |

Compared with the `video-scene-detector` component (which uses classical CV heuristics via PySceneDetect/FFmpeg to group semantically similar frames), `shot-boundary-detection` runs a neural network trained specifically to localize cut points and is generally more accurate on modern edited content.

### 10.3.33 music-generation

Generates or edits music audio. The action's `method` field selects the operation — generate from scratch (also used for MIDI synthesis), cover an existing track in a new style, rewrite a specific region, extend past the end, add an instrument layer, generate accompaniment for a vocal-only stem, or plan an editable ABC score. Uses `driver: custom` with a `family` field to select the model family; ACE-Step also takes a `preset` field for the checkpoint variant, and YuE2 takes `vae`, `ar_adapter`, `nar_adapter`, `backend`, `quantization`, `memory_budget`, and `cpu_offload`. MiniMax-Music3 generates from a structured caption plus section-tagged lyrics with no backend-specific knobs.

```yaml
component:
  type: model
  task: music-generation
  driver: custom
  family: ace-step
  preset: acestep-v15-turbo
  model: /path/to/ace-step-checkpoints
  device: cuda:0
  action:
    method: generate
    prompt: ${input.prompt as text}
    lyrics: ${input.lyrics | ""}
    params:
      duration: 30
      bpm: 120
      key_scale: C
      time_signature: 4/4
      inference_steps: 8
      guidance_scale: 5.0
```

**Supported methods:**

| Method | Purpose | Required fields (beyond common) |
|--------|---------|---------------------------------|
| `generate` | Generate music from scratch | `prompt` (optional `lyrics`, `reference_audio`) |
| `cover` | Cover an existing track in a new style | `source`, `prompt` (optional `lyrics`) |
| `rewrite` | Regenerate a specific `[start_time, end_time]` region | `source`, `start_time`, `end_time`, `prompt` (optional `lyrics`) |
| `extend` | Continue the source past its natural end | `source`, `prompt` (optional `lyrics`) |
| `layer` | Add a new instrument or part on top of the source | `source`, `track_class` (optional `prompt`, `lyrics`) |
| `accompany` | Generate accompaniment for a vocal-only source (`ace-step` only) | `vocal`, `track_classes` (optional `prompt`) |
| `score` | Plan an editable ABC score without rendering audio (`yue2` only) | `style`, `lyrics` |

**Supported families and presets:**
- `ace-step`
  - `acestep-v15-turbo` — fast turbo variant (default `inference_steps: 8`).
  - `acestep-v15-base` — base variant (recommended `inference_steps: 32`).
  - `acestep-v15-sft` — SFT variant (recommended `inference_steps: 50`).
- `midi-ddsp`
  - Synthesizes a monophonic MIDI file with a specific URMP instrument voice (violin, viola, cello, double-bass, flute, oboe, clarinet, saxophone, bassoon, trumpet, horn, trombone, tuba). Uses `method: generate` with `midi` and `instrument` fields. Polyphonic MIDI is rejected.
- `yue2`
  - Full-song generation with editable ABC score planning. `generate` composes from `style` + `lyrics`, `cover` reinterprets a supplied ABC score, and `score` returns only the planned ABC. `params.cot_mode` picks the chain-of-thought style (`full` with chord symbols, `melody` for covers, `off` for direct generation). Renders 48 kHz stereo audio.
- `minimax-music3`
  - Full-song generation from a structured caption plus lyrics tagged with `[verse]`, `[chorus]`, `[bridge]` and similar section markers. `method: generate` is the only supported operation; `params.duration` controls length up to 300 seconds. Renders 44.1 kHz stereo audio via diffusers' `MiniMaxMusic3ModularPipeline`.

`ace-step` and `midi-ddsp` do not accept HuggingFace Hub identifiers — `model` must be a local checkpoint directory. `yue2` and `minimax-music3` accept either a HuggingFace repo ID (e.g. `m-a-p/YuE2-3B`, `MiniMaxAI/MiniMax-Music3`) or a local path.

MIDI-DDSP pins TensorFlow 2.11 and cannot coexist with the host mindor stack, so the component must run under an isolated runtime (`virtualenv`, `docker`, or `apple-container`); native / embedded / process runtimes are rejected at load time.

YuE2's unquantized preset requires a CUDA GPU with BF16 support and ≥24 GB VRAM. Set `quantization.type: fp8`, `cpu_offload: ar`, and a smaller `vae.tile_size` to fit tighter budgets. On macOS < 15.1 the MPS backend cannot execute the VAE's oversized Conv1d layers — set `cpu_offload: vae` (or `cpu_offload: [ar, vae]`) so the decoder runs on CPU. Selecting `backend: vllm` automatically installs the model's `[fast]` extras (vLLM + Triton).

YuE2 accepts two independent adapter surfaces on top of the base pipeline. `nar_adapter` points at a vendor NAR LoRA checkpoint (e.g. Mothersuperior's `nar_lora_joint_v4.safetensors`) whose LoRA deltas are folded into the AR model's NAR path and whose `vae2llm` / `llm2vae` I/O projections replace the base modules — needed when the AR model was fine-tuned on real audio so its NAR path can decode the retrained token dialect. `ar_adapter` accepts one or more AR LoRA adapters (from the yue2-lora-training recipe or similar); `weight` is used as the merge scale applied to `B @ A`. Both fields are optional; when omitted, the stock AR/NAR paths from the base checkpoint are used.

```yaml
component:
  type: model
  task: music-generation
  driver: custom
  family: midi-ddsp
  runtime:
    type: virtualenv
    driver: pyenv
    python: "3.10.14"
  model: /path/to/midi_ddsp_model_weights_urmp_9_10
  action:
    method: generate
    midi: ${input.midi}
    instrument: violin
```

```yaml
component:
  type: model
  task: music-generation
  driver: custom
  family: yue2
  model: m-a-p/YuE2-3B
  device: cuda
  action:
    method: generate
    style: ${input.style as text}
    lyrics: ${input.lyrics as text}
    params:
      cot_mode: full
```

```yaml
component:
  type: model
  task: music-generation
  driver: custom
  family: minimax-music3
  model: MiniMaxAI/MiniMax-Music3
  device: cuda
  action:
    method: generate
    prompt: ${input.prompt as text}
    lyrics: ${input.lyrics as text}
    params:
      duration: 60
```

Audio-producing methods return a PCM audio stream per input (or a list for batched inputs). YuE2's `score` returns `{ abc, truncated }` instead. See the [Model Component reference](../reference/compose/components/model.md#music-generation) for the full per-method field list.

### 10.3.34 music-source-separation

Splits a mixed recording into individual instrument stems (vocals, drums, bass, other). Uses `driver: custom` with a `family` field to select the model backend.

```yaml
component:
  type: model
  task: music-source-separation
  driver: custom
  family: demucs
  model: htdemucs_ft
  device: cpu   # MPS is unsupported for htdemucs_ft; use cpu or cuda
  action:
    audio: ${input.audio as audio}
    params:
      stems: [ vocals ]   # omit to return every stem the model produces
      overlap: 0.25
      shifts: 1
```

**Supported families:**

| Family | Scope | Notes |
|--------|-------|-------|
| `demucs` | Four-stem (or six-stem) separation | Meta AI's Hybrid Transformer Demucs. `htdemucs_ft` is a fine-tuned ensemble; `htdemucs_6s` adds `guitar` + `piano` stems |
| `mdx-net` | Vocal isolation | UVR MDX-Net via ONNX Runtime. Instrumental stem is derived by subtracting vocals from the mix |
| `bs-roformer` | Configurable stem separation | lucidrains' Band-Split RoFormer. Architecture-only package — point `model` at a pretrained `.ckpt`/`.safetensors` and match `params` to the checkpoint |
| `mel-band-roformer` | Configurable stem separation | Mel-band variant of BS-RoFormer. Requires `params.sample_rate` to match the checkpoint (mel filter bank is baked in at construction time) |

When one stem is requested, the action returns a single audio stream. When multiple stems are requested (e.g. `stems: [vocals, drums, bass, other]`) — or when `stems` is omitted so every stem the model produces is returned — it returns a `{ "<stem_name>": <stream>, ... }` map. Higher `shifts` and `overlap` trade wall-clock time for cleaner separation.

Chain with `music-transcription` to transcribe each stem into its own MIDI, or with `speech-to-text` on the vocal stem for cleaner lyric transcription. See the [Model Component reference](../reference/compose/components/model.md#music-source-separation) for the full per-family field list.

### 10.3.35 music-transcription

Transcribes recorded audio into a MIDI file and a JSON list of note events (start time, end time, pitch, velocity). Uses `driver: custom` with a `family` field to select the model backend.

```yaml
component:
  type: model
  task: music-transcription
  driver: custom
  family: basic-pitch
  device: auto
  action:
    audio: ${input.audio as audio}
    return_pitch_bends: false
    params:
      onset_threshold: 0.5
      frame_threshold: 0.3
      minimum_note_length: 58.0
```

**Supported families:**

| Family | Scope | Notes |
|--------|-------|-------|
| `basic-pitch` | Polyphonic, instrument-agnostic | Spotify Basic Pitch (ICASSP-2022); runs on CPU via ONNX; checkpoint ships inside the wheel |
| `piano-transcription` | 88-key piano only | ByteDance Piano Transcription; detects sustain-pedal events; auto-downloads ~180 MB checkpoint on first use |

The action returns a dict with two fields per input: `midi` (a MIDI file) and `notes` (a JSON list of `{start_time, end_time, pitch, velocity}` objects with times in seconds and pitch as MIDI note number). Basic Pitch adds a per-note `pitch_bends` array when `return_pitch_bends` is enabled. Piano Transcription bakes pedal events into the MIDI directly.

Chain with `music-source-separation` to transcribe each stem of a mix independently (e.g. transcribe the vocal line and the accompaniment as separate parts). See the [Model Component reference](../reference/compose/components/model.md#music-transcription) for the full per-family field list.

### 10.3.36 music-beat-tracking

Detects beat and downbeat positions in a music recording. Each detected beat carries its position within the measure — useful for beat-synchronised editing, tempo/meter analysis, DJ-style warping, and structural segmentation. Uses `driver: custom` with a `family` field to select the model backend.

```yaml
component:
  type: model
  task: music-beat-tracking
  driver: custom
  family: beat-this
  device: auto
  model: final0
  dbn: false
  action:
    audio: ${input.audio as audio}
    return_metadata: true
```

**Supported families:**

| Family | Backend | Notes |
|--------|---------|-------|
| `beat-this` | CPJKU Beat This! (ISMIR 2024) | Transformer-based joint beat + downbeat estimator; checkpoints auto-download from HuggingFace; optional madmom DBN post-processing via `dbn: true` |

The action returns a dict per input with a `beats` list — each event carries `time` (seconds), `is_downbeat` (`true` at each measure start), and `beat_number` (position within the measure, `1` on downbeats and `2, 3, ...` on subsequent beats; `null` for pickup beats before the first downbeat). When `return_metadata: true`, `duration` is also included.

See the [Model Component reference](../reference/compose/components/model.md#music-beat-tracking) for the full per-family field list.

### 10.3.37 music-pitch-estimation

Estimates the per-frame fundamental frequency (f0) of a monophonic recording and returns a dense pitch contour. Useful for melody extraction, vocal intonation analysis, score alignment, and frame-by-frame pitch-shift / autotune / vocoder driving. Uses `driver: custom` with a `family` field to select the model backend.

```yaml
component:
  type: model
  task: music-pitch-estimation
  driver: custom
  family: pesto
  device: auto
  model: mir-1k_g7
  action:
    audio: ${input.audio as audio}
    pitch_unit: hz
    params:
      reduction: alwa
```

For long recordings or live inputs, enable chunked streaming to emit per-frame events progressively:

```yaml
component:
  type: model
  task: music-pitch-estimation
  driver: custom
  family: pesto
  model: mir-1k_g7
  sample_rate: 48000
  streaming:
    chunk_size: 240          # 5 ms @ 48 kHz
    max_batch_size: 4
  action:
    audio: ${input.audio as audio}
    streaming: true
```

**Supported families:**

| Family | Backend | Notes |
|--------|---------|-------|
| `pesto` | Sony CSL PESTO (ISMIR 2023) | Self-supervised, transposition-equivariant pitch estimator. Supports `torch` (default) and `onnx` backends; ONNX requires a pre-exported graph via `python -m realtime.export_onnx` from the PESTO repository. |

The action returns a pitch contour dict per input with a `frames` list — each frame carries `time` (seconds, hop-aligned), `pitch` (Hz when `pitch_unit: hz`, fractional MIDI semitones when `pitch_unit: semitone`), `confidence` (voiced-frame probability in [0, 1]), and `volume` (frame energy, linear scale). When `return_metadata: true`, `sample_rate`, `frame_rate`, and `duration` are also included. In streaming mode, the response is a chunked stream of typed events — each chunk carries a `type` field: `type: "frame"` events hold the per-frame fields above, and a single trailing `type: "metadata"` event (emitted when `return_metadata: true`) carries `sample_rate`, `frame_rate`, `duration`, and `frame_count`.

PESTO is a monophonic estimator — confidence collapses on chords and dense mixtures. For polyphonic input, pre-separate a monophonic stem with a `music-source-separation` component first.

See the [Model Component reference](../reference/compose/components/model.md#music-pitch-estimation) for the full per-family field list.

### 10.3.38 talking-head

Animates a still portrait so it lip-syncs (and moves the head) to a driving audio clip. In contrast to `lip-sync` — which edits the mouth of an existing video — `talking-head` synthesises head motion and expression from a single image. Uses `driver: custom` with a `family` field to select the model backend.

```yaml
component:
  type: model
  task: talking-head
  driver: custom
  family: sadtalker
  preset: v0.0.2-256
  preprocessor: full
  model: vinthony/SadTalker
  device: cuda:0
  action:
    image: ${input.image as image}
    audio: ${input.audio as audio}
    params:
      still: true
      expression_scale: 1.0
      pose_style: 0
```

**Supported families:**

| Family | Presets | Notes |
|--------|---------|-------|
| `sadtalker` | `v0.0.2-256`, `v0.0.2-512` | Classical Audio2Coeff + face renderer; 256 preset needs ~6 GB VRAM, 512 needs ~12 GB. Exposes reference-video motion transfer and manual yaw/pitch/roll keyframes. |
| `hallo2` | (single build) | Diffusion-based portrait animator with long-video chunk-and-blend mode. Exposes per-signal weights (pose/face/lip) and optional built-in super-resolution. |
| `hallo3` | (single build) | Newer DiT-based portrait video generator; accepts an optional text prompt. Higher quality at the cost of longer inference. |
| `sonic` | (single build) | LeonJoe13/Sonic with SVD-XT backbone and whisper-tiny audio embedding; produces expressive head motion. |
| `echomimic` | `v1`, `v2` | AntGroup EchoMimic: v1 for portrait framing, v2 for half-body with optional motion-sync reference video. |
| `float` | (single build) | Flow-matching portrait animator with per-emotion conditioning; the fastest of the diffusion-family options. |

**Key action fields** (family-dependent — see the reference for the full list):

- `image`, `audio` — required inputs; both can be single values, lists, or streams.
- `params.frame_rate` — output frame rate (default 25).
- `params.inference_steps` — number of denoising / flow-matching steps (families that expose it).
- `params.cfg_scale`, `params.guidance_scale` — classifier-free guidance controls.
- `params.still` (SadTalker), `params.crop` (Float) — keep the head/body still while only the mouth animates.
- `params.enhancer` — optional face enhancer (`gfpgan`, `RestoreFormer`) applied per frame (SadTalker).
- `params.long_video` — enable window-and-blend for audio longer than the model's context window (Hallo2, Hallo3).

The result is an mp4 stream (or a list of streams for batched inputs), each with `format: "mp4"` and an `fps` attribute matching the requested frame rate. See the [Model Component reference](../reference/compose/components/model.md#talking-head) for the full per-family field list.

### 10.3.39 lip-sync

Re-syncs a face video's mouth movements to a driving audio clip. Only the mouth region is regenerated; identity, expression, head pose, and background come straight from the source video. Uses `driver: custom` with a `family` field to select the model backend.

```yaml
component:
  type: model
  task: lip-sync
  driver: custom
  family: wav2lip
  preset: wav2lip-gan
  device: cuda:0
  action:
    video: ${input.video as video}
    audio: ${input.audio as audio}
    params:
      face_crop_scale: 0.1
      resize_factor: 1
      face_smoothing: true
```

**Supported families:**

| Family | Presets | Notes |
|--------|---------|-------|
| `wav2lip` | `wav2lip`, `wav2lip-gan` | Classical GAN-based lip-sync; smallest VRAM footprint, fastest inference. Auto-fetches the preset checkpoint from the Easy-Wav2Lip release mirror. |
| `musetalk` | `v1`, `v15` | Diffusion-latent VAE+UNet with InsightFace + Whisper front-end. Higher quality than Wav2Lip; v1.5 uses parsing-based blending. Auto-fetches `TMElyralab/MuseTalk`. |
| `latentsync` | `1.5`, `1.6` | ByteDance diffusion-based lip-sync; sharpest output at 512×512 (v1.6). Requires ~12GB VRAM for v1.6, ~6GB for v1.5. Auto-fetches `ByteDance/LatentSync-<preset>`. |

**Key action fields** (family-dependent — see the reference table for the full list):

- `video`, `audio` — required inputs; both can be single values, lists, or streams.
- `params.frame_rate` — output frame rate; defaults to the source video's frame rate when unset.
- `params.face_bounding_box` — LTRB pixel tuple that bypasses face detection (Wav2Lip). Provide when the source video's automatic detection fails.
- `params.face_crop_scale` — Columbia-style face crop scale applied before the model consumes the crop (Wav2Lip, MuseTalk v1.5). Increase to keep the chin from getting clipped on close-up shots.
- `params.parsing_mode` — face parsing region used for blending: `jaw`, `neck`, or `raw` (MuseTalk v1.5).
- `params.inference_steps`, `params.guidance_scale` — diffusion sampling controls (LatentSync).
- `params.generator_batch_size` — UNet inference batch (Wav2Lip, MuseTalk).
- `params.use_float16` — fp16 inference for a memory and latency win (MuseTalk, LatentSync).

If the audio is longer than the video, Wav2Lip and MuseTalk loop the source frames (ping-pong for MuseTalk, forward-repeat for Wav2Lip) to fill the timeline. LatentSync produces exactly the audio-length duration and trims the source video to match.

The result is an mp4 stream (or a list of streams for batched inputs), each with `format: "mp4"` and an `fps` attribute matching the output frame rate. See the [Model Component reference](../reference/compose/components/model.md#lip-sync) for the full per-family field list.

### 10.3.40 motion-generation

Generates 3D human or humanoid motion sequences from a text prompt. The output is a diffusion-sampled sequence of joint positions, rotation matrices, and foot-contact labels at the model's native frame rate, packaged as an NPZ file. Uses `driver: custom` with a `family` field to select the model backend.

```yaml
component:
  type: model
  task: motion-generation
  driver: custom
  family: kimodo
  preset: Kimodo-SOMA-RP-v1.1
  device: cuda
  action:
    method: generate
    prompt: ${input.prompt as text}
    seed: ${input.seed as integer}
    params:
      duration: 6.0
      diffusion_steps: 20
      cfg_weight: [2.0, 2.0]
```

**Supported families:**

| Family | Backend | Notes |
|--------|---------|-------|
| `kimodo` | [NVIDIA Kimodo](https://research.nvidia.com/labs/sil/projects/kimodo/) | Kinematic motion diffusion model trained on ~700 h of mocap. Preset selects the skeleton (SOMA, Unitree G1, SMPL-X); checkpoint is auto-pulled from `nvidia/<preset>` on first use. |

**Kimodo presets:**
- `Kimodo-SOMA-RP-v1.1` *(default)* — SOMA 77-joint skeleton, Bones Rigplay 1 (700 h).
- `Kimodo-SOMA-SEED-v1.1` — SOMA skeleton, BONES-SEED subset (288 h).
- `Kimodo-G1-RP-v1` — Unitree G1 robot skeleton, Bones Rigplay 1.
- `Kimodo-G1-SEED-v1` — Unitree G1 skeleton, BONES-SEED subset.
- `Kimodo-SMPLX-RP-v1` — SMPL-X skeleton (research license).

Kimodo is officially tested only on CUDA (RTX 3090 / 4090 / A100, ~17 GiB VRAM). Set `text_encoder_device: cpu` to keep the LLM2Vec text encoder off the GPU and drop VRAM usage to under ~3 GiB. macOS is not officially supported — `device: cpu` works but is slow, and `device: mps` may fail at inference time on unsupported operators.

The result is a `BytesStreamResource` with content type `application/x-npz` per input (or a list for batched inputs). The NPZ payload contains `posed_joints [T,J,3]`, `global_rot_mats` / `local_rot_mats [T,J,3,3]`, `foot_contacts [T,4]`, `root_positions`, `smooth_root_pos`, `global_root_heading`, and `fps`. Kinematic constraints (full-body keyframes, 2D waypoints, end-effector targets) are supported by Kimodo's underlying API but not yet exposed through this component. See the [Model Component reference](../reference/compose/components/model.md#motion-generation) for the full field list.

---

## 10.4 Model Configuration (Device, Precision, Batch Size)

### Device Configuration

```yaml
component:
  type: model
  task: text-generation
  model: gpt2
  device: cuda         # 'cuda', 'cpu', 'mps' (Apple Silicon)
  device_mode: single  # 'single', 'auto' (multi-GPU)
```

**Device options:**
- `cuda`: NVIDIA GPU
- `cpu`: CPU only
- `mps`: Apple Silicon GPU (M1/M2/M3)

**Device modes:**
- `single`: Single GPU
- `auto`: Automatic distribution across multiple GPUs

Multi-GPU example:
```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-70b-hf
  device: cuda
  device_mode: auto  # Automatically distribute across GPUs
```

### Precision Configuration

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  precision: float16  # 'auto', 'float32', 'float16', 'bfloat16'
```

**Precision options:**
- `auto`: Automatic selection (float16 for GPU, float32 for CPU)
- `float32`: Highest accuracy, most memory usage
- `float16`: Half memory, faster inference (CUDA)
- `bfloat16`: Alternative to float16, more stable (modern GPUs)

Precision comparison:

| Precision | Memory | Speed | Accuracy | Recommended Use |
|-----------|--------|-------|----------|-----------------|
| float32 | 100% | Baseline | Highest | CPU, high accuracy needed |
| float16 | 50% | 2x faster | Slightly reduced | CUDA GPU |
| bfloat16 | 50% | 2x faster | More stable than float16 | Modern GPUs (A100, H100) |

### Quantization

Quantization to reduce memory and increase speed:

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  quantization: int8  # 'int8', 'int4', 'fp4', 'nf4' (omit for no quantization)
```

**Quantization options:**
- (omit `quantization:`): No quantization (default)
- `int8`: 8-bit integer (requires bitsandbytes)
- `int4`: 4-bit integer (requires bitsandbytes)
- `fp4`: 4-bit floating-point (requires bitsandbytes)
- `nf4`: 4-bit NormalFloat (for QLoRA)

You can also expand `quantization` into a full config:

```yaml
quantization:
  type: nf4
  compute_dtype: bfloat16
  double_quant: true
```

### Batch Size

```yaml
component:
  type: model
  task: text-classification
  model: distilbert-base-uncased
  action:
    batch_size: 32  # Number of inputs to process at once
```

Batch size selection guide:
- **Small batch (1-8)**: Low latency, real-time inference
- **Medium batch (16-32)**: Balanced throughput/latency
- **Large batch (64+)**: Maximum throughput, batch processing

### Low-Memory Loading

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-70b-hf
  low_cpu_mem_usage: true  # Minimize CPU RAM usage
  device: cuda
```

---

## 10.5 Using LoRA/PEFT Adapters

LoRA (Low-Rank Adaptation) is a technique for adapting models to specific tasks by adding small adapter modules without fine-tuning the entire model.

Adapters follow a **register-then-activate** model: the component declares which adapters are available (name + source), and each action picks which adapters to activate along with their weights. Actions without a `peft_adapter` field run on the base model only.

### Registering and Activating a LoRA Adapter

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  peft_adapter:
    - type: lora
      name: alpaca
      model: tloen/alpaca-lora-7b
  action:
    prompt: ${input.prompt as text}
    peft_adapter:
      - name: alpaca
```

### Multiple LoRA Adapters

Register multiple adapters on the component and blend them per action:

```yaml
component:
  type: model
  task: text-generation
  model:
    provider: huggingface
    repository: meta-llama/Llama-2-7b-hf
    token: ${env.HUGGINGFACE_TOKEN}
  peft_adapter:
    - type: lora
      name: alpaca
      model: tloen/alpaca-lora-7b
    - type: lora
      name: assistant
      model: plncmm/guanaco-lora-7b
  action:
    prompt: ${input.prompt as text}
    peft_adapter:
      - name: alpaca
        weight: 0.7
      - name: assistant
        weight: 0.8
```

### Adapter Weights

Control each adapter's influence with the `weight` parameter at the action level:

```yaml
action:
  peft_adapter:
    - name: style-adapter
      weight: 0.5  # 50% influence
```

- `weight: 0.0`: Effectively disables the adapter
- `weight: 0.5`: 50% applied
- `weight: 1.0`: 100% applied (default)

### Local LoRA Adapters

Use adapters from the local filesystem by registering a local path:

```yaml
component:
  peft_adapter:
    - type: lora
      name: custom-lora
      model:
        provider: local
        path: /path/to/lora/adapter
  action:
    peft_adapter:
      - name: custom-lora
```

### LoRA Use Cases

**1. Domain Adaptation**
```yaml
# Medical domain specialized model
component:
  peft_adapter:
    - type: lora
      name: medical
      model: medalpaca/medalpaca-lora-7b
  action:
    peft_adapter:
      - name: medical
```

**2. Style Control**
```yaml
# Combining multiple writing styles
component:
  peft_adapter:
    - type: lora
      name: formal
      model: user/formal-writing-lora
    - type: lora
      name: technical
      model: user/technical-lora
  action:
    peft_adapter:
      - name: formal
        weight: 0.6
      - name: technical
        weight: 0.4
```

**3. Multilingual Support**
```yaml
# Enhancing Korean language support
component:
  peft_adapter:
    - type: lora
      name: korean
      model: beomi/llama-2-ko-7b-lora
  action:
    peft_adapter:
      - name: korean
```

### YuE2 Music-Generation Adapters

The `music-generation` task's `family: yue2` driver merges LoRA adapters directly into the base pipeline's weights (rather than going through the `peft` library). Two independent adapter surfaces are exposed:

- **`ar_adapter`** — one or more AR LoRAs (typically user-trained). `weight` is the merge scale (`W += weight · B @ A`) applied to the AR path's `self_attn` + `mlp` linears. Both `.safetensors` (with `ar.layers.{i}.{proj}.lora_{A,B}` keys, e.g. exports from the yue2-lora-training recipe) and `.pt` checkpoints are accepted; any `cursor_head.*` tensors present in a training checkpoint are ignored at inference time.
- **`nar_adapter`** — a vendor NAR LoRA checkpoint. The Mothersuperior real-audio tokenizer repository publishes several joint versions (`nar_lora_joint_v4/v5/v8/v9`); pin the exact filename since the head + LoRA files are version-matched. When set, its LoRA deltas fold into the NAR path (`nar_self_attn` + `nar_mlp`) and its `vae2llm` / `llm2vae` I/O projections replace the base modules. Required when the AR model was fine-tuned on real audio so the NAR path can decode the retrained token dialect.

Both fields are optional and independent — either can be used alone or together, and omitting both keeps the stock AR/NAR paths from the base checkpoint.

```yaml
component:
  type: model
  task: music-generation
  driver: custom
  family: yue2
  model: m-a-p/YuE2-3B
  device: cuda
  nar_adapter:
    model:
      repository: Mothersuperior/yue2-mothersuperior-realaudio-tokenizer-v4
      filename: nar_lora_joint_v4.safetensors
  ar_adapter:
    - model: ./out/my-artist.safetensors
      weight: 1.0
  action:
    method: generate
    style: ${input.style as text}
    lyrics: ${input.lyrics as text}
```

---

## 10.6 Model Serving Frameworks

For large-scale production environments or high-performance inference, dedicated model serving frameworks can be used.

> **Important:** Model serving frameworks like vLLM and Ollama use local models but are accessed through `http-server` or `http-client` components via HTTP API, not `model` components. This is because a separate server process loads and serves the model.

### vLLM

vLLM is a high-performance inference engine for large language models.

#### vLLM Features

- **PagedAttention**: Memory-efficient attention mechanism
- **Continuous batching**: High throughput
- **Fast inference**: Optimized CUDA kernels
- **OpenAI-compatible API**: Easy integration with existing code

#### vLLM Configuration Example

```yaml
component:
  type: http-server
  manage:
    install:
      - bash
      - -c
      - |
        eval "$(pyenv init -)" &&
        (pyenv activate vllm 2>/dev/null || pyenv virtualenv $(python --version | cut -d' ' -f2) vllm) &&
        pyenv activate vllm &&
        pip install vllm
    start:
      - bash
      - -c
      - |
        eval "$(pyenv init -)" &&
        pyenv activate vllm &&
        python -m vllm.entrypoints.openai.api_server
          --model Qwen/Qwen2-7B-Instruct
          --port 8000
          --served-model-name qwen2-7b-instruct
          --max-model-len 2048
  port: 8000
  action:
    method: POST
    path: /v1/chat/completions
    headers:
      Content-Type: application/json
    body:
      model: qwen2-7b-instruct
      messages:
        - role: user
          content: ${input.prompt as text}
      max_tokens: 512
      temperature: ${input.temperature as number | 0.7}
      stream: true
    stream_format: json
    output: ${response[].choices[0].delta.content}
```

#### vLLM Parameters

**Server parameters:**
- `--model`: Model name or path
- `--port`: Server port
- `--host`: Bind host
- `--served-model-name`: Model name for API
- `--max-model-len`: Maximum sequence length
- `--tensor-parallel-size`: Tensor parallelism (multi-GPU)
- `--dtype`: Data type (auto, float16, bfloat16)

**Inference parameters:**
- `max_tokens`: Maximum tokens to generate
- `temperature`: Generation randomness
- `top_p`: Nucleus sampling
- `streaming`: Enable streaming response

### Ollama

Ollama is a simple tool for running large language models locally.

#### Ollama Features

- **Easy installation**: One-click install
- **Model library**: Pre-optimized models
- **Low barrier to entry**: No complex configuration
- **REST API**: Simple HTTP interface

#### Ollama Automatic Management (http-server component)

When model-compose automatically installs and runs Ollama:

```yaml
component:
  type: http-server
  manage:
    install:
      - bash
      - -c
      - |
        # macOS/Linux
        curl -fsSL https://ollama.ai/install.sh | sh
        # Download model
        ollama pull llama2
    start: [ ollama, serve ]
  port: 11434
  method: POST
  path: /api/generate
  headers:
    Content-Type: application/json
  body:
    model: llama2
    prompt: ${input.prompt as text}
    stream: false
  output:
    response: ${response.response}
```

**Streaming example:**

```yaml
component:
  type: http-server
  manage:
    start: [ ollama, serve ]
  port: 11434
  method: POST
  path: /api/generate
  body:
    model: llama2
    prompt: ${input.prompt as text}
    stream: true
  stream_format: json
  output: ${response[].response}
```

**Chat API:**

```yaml
component:
  type: http-server
  manage:
    start: [ ollama, serve ]
  port: 11434
  method: POST
  path: /api/chat
  body:
    model: llama2
    messages: ${input.messages}
  output:
    message: ${response.message.content}
```

#### Using Existing Ollama Server (http-client)

When an Ollama server is already running:

```yaml
component:
  type: http-client
  endpoint: http://localhost:11434/api/generate
  method: POST
  body:
    model: llama2
    prompt: ${input.prompt as text}
  output:
    response: ${response.response}
```

### TGI (Text Generation Inference)

HuggingFace's production-level inference server.

```yaml
component:
  type: http-client
  endpoint: http://localhost:8080/generate
  method: POST
  headers:
    Content-Type: application/json
  body:
    inputs: ${input.prompt as text}
    parameters:
      max_new_tokens: 512
      temperature: 0.7
      top_p: 0.9
  output:
    generated_text: ${response.generated_text}
```

### Framework Comparison

| Framework | Pros | Cons | Recommended Use |
|-----------|------|------|-----------------|
| **vLLM** | Best performance, high throughput | Complex setup, CUDA only | Production, large-scale services |
| **Ollama** | Easy installation, low barrier | Limited models, limited control | Development, prototyping, personal use |
| **TGI** | HuggingFace integration, stability | Slower than vLLM | When using HuggingFace ecosystem |
| **transformers** | Maximum compatibility, customization | Lower performance | Research, experiments, custom models |

---

## 10.7 Performance Optimization Tips

### 1. Choose Appropriate Precision

```yaml
# With GPU
component:
  type: model
  model: large-model
  precision: float16  # or bfloat16 (modern GPUs)
  device: cuda

# CPU only
component:
  type: model
  model: small-model
  precision: float32  # float32 more stable on CPU
  device: cpu
```

### 2. Use Quantization

```yaml
# When memory is limited
component:
  type: model
  model: meta-llama/Llama-2-13b-hf
  quantization: int8  # ~50% memory reduction
  device: cuda
```

### 3. Appropriate Batch Size

```yaml
# Optimize throughput
component:
  type: model
  task: text-classification
  model: bert-base
  action:
    batch_size: 32  # Adjust to GPU memory
```

### 4. Model Caching

```yaml
# Cache for model reuse
component:
  type: model
  model:
    provider: huggingface
    repository: gpt2
    cache_dir: /data/model-cache  # Use fast SSD
```

### 5. Use Multiple GPUs

```yaml
# Model parallelism
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-70b-hf
  device: cuda
  device_mode: auto  # Automatically distribute across GPUs
```

### Common Performance Issues and Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| Slow first run | Model download, compilation | Pre-download model, warmup |
| OOM (Out of Memory) | Model larger than GPU memory | Quantization, lower precision, smaller batch |
| Low throughput | Small batch size | Increase batch size |
| High latency | Large batch size | Decrease batch size, real-time processing |
| Unstable output | float16 precision issue | Use bfloat16 or float32 |

---

## 10.8 On-Demand Model Loading

On-demand loading lets model components **lazy-load on first use** and **auto-unload when idle or when another model needs the memory**. It is the natural policy when you have more declared models than fit in device memory at once — for example, three different 7B models sharing a 24 GB GPU, used one at a time.

The feature is **opt-in per component**. Non-model components are unaffected. Without on-demand, models behave as before: preloaded at controller startup and resident for the process lifetime.

### When to Use

Enable on-demand for a component when **any** of the following is true:

- Multiple heavy models share one GPU and are not used concurrently
- Some models are called frequently and others rarely (reclaim memory for the active set)
- You want a fast controller startup for development (skip preload)

Leave on-demand **off** for components that are always hot: embedding models backing a vector store, a routing classifier on every request, etc. Those should preload and stay resident.

### Enabling On-Demand

Three fields on a model component control the lifecycle:

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  device: cuda
  preload: false            # skip load at controller startup
  on_demand: true           # unload when idle / under memory pressure
  demands:
    - device: cuda:0
      memory: 14GB          # per-device memory this model needs
```

- `preload` (default `true`) — load at controller startup. Set to `false` to defer until first request.
- `on_demand` (default `false`) — enable auto-unload. Accepts `true` (uses defaults) or a config object (see [Tuning](#tuning-on-demand-behavior) below).
- `demands` (required when `on_demand: true`) — declared memory per device. The residency manager uses this to decide which model to evict when space is needed. A single-device model can also be written as a flat object: `demands: { device: cuda:0, memory: 14GB }`.

**Combinations:**

| `preload` | `on_demand` | Behavior |
|---|---|---|
| `true` (default) | `false` (default) | Load at startup, stay resident forever. **Legacy default.** |
| `false` | `false` | Load on first request, stay resident after. |
| `false` | `true` | Load on first request, auto-unload when idle. Most common for on-demand. |
| `true` | `true` | Load at startup, but may still be unloaded under memory pressure. |

### How It Works

**At startup:** Components with `preload: true` load and claim their declared memory in the residency ledger. Components with `preload: false` just register with the ledger and wait. The log line `Component 'X': model will be loaded on demand` confirms a component is waiting.

**On first request:** The lifecycle manager admits the request (checking whether declared memory fits on the target device, evicting other on-demand models if needed), then loads the model. Elapsed time is logged as `Component 'X': model loaded in Ys`. Subsequent requests reuse the resident model.

**When idle:** After the last in-flight request finishes, an idle timer starts (default **5 minutes**). If no new request arrives before it fires, the model is unloaded. Each new request resets the timer. Log lines: `idle timeout reached, evicting model` → `model unloaded`.

**Under memory pressure:** When a component asks for admission and the device doesn't have room, the residency manager picks eviction candidates on that device — lowest-priority first, then least-recently-used — and unloads them before admitting the newcomer. If no evictable candidate exists, the request waits (up to `admission_timeout`) and eventually fails with `InsufficientMemoryError`.

**Device scope:** Only cuda devices are capacity-tracked. `cpu` and `mps` are treated as **unbounded** — on-demand is still useful there for idle unload, but admission never blocks for memory. This matches the reality that CPU RAM pressure is handled by the OS, and Apple Silicon unified memory doesn't expose a usable "free" number.

### Tuning On-Demand Behavior

The `on_demand` field can be a config object with these knobs (all have defaults):

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  device: cuda
  preload: false
  demands:
    - device: cuda:0
      memory: 14GB
  on_demand:
    priority: normal          # lowest | low | normal | high | highest
    idle_timeout: 5m          # unload after this much idle time; "0s" disables
    cooldown_period: 30s      # protect from re-eviction right after unload
    eviction_grace_period: 10s # protect from eviction right after load
    admission_timeout: 30s    # fail an admission request that can't be satisfied within this window
```

- **`priority`** — governs eviction order. When memory is tight, the residency manager evicts the lowest-priority candidates first. Use `high` or `highest` for latency-sensitive models; `low` or `lowest` for background / batch jobs. Within the same priority, least-recently-used goes first.
- **`idle_timeout`** — how long a model may sit idle before auto-unload. Longer values trade memory for fewer reloads. Set `"0s"` to disable idle unload (model stays until evicted by pressure).
- **`cooldown_period`** — after a model is unloaded, it is protected from being chosen as an eviction candidate for this window. Prevents thrashing (unload → immediately reload → unload again).
- **`eviction_grace_period`** — after a model is loaded, it is protected from being chosen as an eviction candidate for this window. Guards a freshly loaded model from being kicked out before it serves its first request.
- **`admission_timeout`** — maximum wait for an admission request. If the device stays full past this window (every candidate is pinned by in-use requests, cooldown, or grace), the request raises `InsufficientMemoryError`.

Duration fields accept strings (`"5m"`, `"30s"`, `"500ms"`) or numeric seconds (`30`, `0.5`).

### Multiple Models on One GPU

```yaml
components:
  - id: generator
    type: model
    task: text-generation
    model: meta-llama/Llama-2-7b-hf
    device: cuda
    preload: false
    on_demand:
      priority: high        # evicted last
      idle_timeout: 10m
    demands:
      - device: cuda:0
        memory: 14GB

  - id: classifier
    type: model
    task: text-classification
    model: distilbert-base-uncased
    device: cuda
    preload: false
    on_demand:
      priority: low         # evicted first
      idle_timeout: 2m
    demands:
      - device: cuda:0
        memory: 1GB

  - id: embedder
    type: model
    task: text-embedding
    model: sentence-transformers/all-MiniLM-L6-v2
    device: cuda
    preload: true           # always resident
    demands:
      - device: cuda:0
        memory: 500MB
```

On a 16 GB GPU, this configuration keeps the embedder permanently resident (500 MB), loads the generator or classifier on demand, and when both compete, the `low`-priority classifier is unloaded first.

### Observability

On-demand transitions log at `INFO` level:

| Event | Log line |
|---|---|
| Startup, no preload | `Component 'X': model will be loaded on demand` |
| Startup, preload done | `Component 'X': model preloaded in Ys` |
| Lazy load after a request | `Component 'X': model loaded in Ys` |
| Idle timer fires | `Component 'X': idle timeout reached, evicting model` |
| Unload complete | `Component 'X': model unloaded` |
| Eviction by residency manager | `Evicting candidate 'X' failed: ...` (only on failure) |

Lifecycle state is also readable programmatically via the `lifecycle_state` property on the component (values from `UNLOADED` / `LOADING` / `LOADED` / `UNLOADING` / `ERROR`), but this is primarily a debugging aid — normal operation does not need to inspect it.

### Troubleshooting

**`'demands' is required when 'on_demand' is enabled`** — on-demand needs the memory hint to decide eviction. Add a `demands` entry for each device the model uses.

**`InsufficientMemoryError: admission timeout`** — the device stays full past `admission_timeout`. Causes and remedies:
- All candidates are in use (counters > 0). Nothing to do but wait or raise `admission_timeout`.
- Candidates are in `cooldown_period` or `eviction_grace_period`. Lower those windows if thrashing isn't a concern.
- Declared `memory` is larger than any single eviction can free (e.g. one `cuda:0` entry at 20 GB on a 16 GB GPU). Lower the demand, or free memory outside model-compose.

**Model unloads too aggressively** — raise `idle_timeout`, or move the component to `preload: true` + `on_demand: false` if it should never unload.

**Model reloads too often (thrashing)** — raise `cooldown_period` and/or `eviction_grace_period`, or raise this model's `priority` so lower-priority candidates are evicted first.

**Mac / CPU: on-demand "works" but memory isn't tracked** — expected. `cpu` and `mps` are treated as unbounded in the residency ledger (admission never blocks for memory). Idle unload still fires, which is the useful part on a laptop.

---

## Next Steps

Try it out:
- Test various models from HuggingFace Hub
- Experiment with quantization and precision settings
- Load and merge LoRA adapters
- Optimize throughput with batch processing

---

**Next Chapter**: [11. Model Training](./11-model-training.md)
