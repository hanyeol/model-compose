# Model-Compose Examples

This directory contains practical examples demonstrating the features and use cases of model-compose. Each example includes a ready-to-run `model-compose.yml` configuration file along with locale-specific READMEs.

## 📋 Quick Start

To run any example:

```bash
cd examples/<category>/<example-name>
model-compose up
```

Or run a workflow directly:

```bash
cd examples/<category>/<example-name>
model-compose run <workflow-name> --input '{"key": "value"}'
```

---

## 📂 Example Structure

Each example directory typically contains:

```
example-name/
├── model-compose.yml       # Main configuration file
├── README.md               # Example-specific documentation (English)
├── README.ko.md            # Korean documentation
├── README.zh-cn.md         # Simplified Chinese documentation
└── .env.sample             # Environment variable template (optional)
```

---

## 🔑 Environment Variables

Many examples require API keys. Create a `.env` file in the example directory:

```bash
# OpenAI examples
OPENAI_API_KEY=your-api-key

# Anthropic examples
ANTHROPIC_API_KEY=your-api-key

# xAI examples
XAI_API_KEY=your-api-key

# ElevenLabs examples
ELEVENLABS_API_KEY=your-api-key

# HuggingFace examples
HUGGINGFACE_TOKEN=your-token-here
```

---

## 🗂️ Categories

The examples are organized into the following top-level categories:

| Category | What it covers |
|---|---|
| [`model-providers/`](./model-providers/) | External model APIs (OpenAI, Anthropic, xAI, Google, ElevenLabs, vLLM) |
| [`model-tasks/`](./model-tasks/) | Local model tasks (chat, embedding, TTS, vision, etc.) via HuggingFace / llama.cpp / vLLM |
| [`model-pipelines/`](./model-pipelines/) | Multi-task model pipelines (e.g. TTS → STT round-trip) |
| [`agents/`](./agents/) | Autonomous agents with ReAct loops and tool use |
| [`showcases/`](./showcases/) | End-to-end pipelines combining multiple components |
| [`media-processing/`](./media-processing/) | Audio, video, and image processing components |
| [`media-broadcast/`](./media-broadcast/) | Live broadcasting pipelines (RTMP, YouTube Live) |
| [`web-automation/`](./web-automation/) | Web scraping and browser automation |
| [`text-processing/`](./text-processing/) | Text splitting and preprocessing |
| [`data-streaming/`](./data-streaming/) | Streaming inputs/outputs (frames, live chat) |
| [`job-flow/`](./job-flow/) | Workflow control: conditional routing, hooks, interrupts |
| [`workflow-queue/`](./workflow-queue/) | Distributed workflow execution via a queue |
| [`mcp-servers/`](./mcp-servers/) | Building MCP (Model Context Protocol) servers |
| [`integrations/`](./integrations/) | External infrastructure (channels, stores, search, datasets, gateway) |
| [`runtime/`](./runtime/) | Component execution runtimes (Docker, Apple Container, virtualenv, etc.) |

---

## 🎯 Examples by Category

### Model Providers

External model APIs accessed through HTTP clients.

#### OpenAI
- [openai-chat-completions](./model-providers/openai/openai-chat-completions/) — Chat with GPT models
- [openai-chat-completions-stream](./model-providers/openai/openai-chat-completions-stream/) — Streaming chat responses
- [openai-audio-speech](./model-providers/openai/openai-audio-speech/) — Text-to-speech using OpenAI TTS
- [openai-audio-transciptions](./model-providers/openai/openai-audio-transciptions/) — Audio transcription (Whisper)
- [openai-image-generations](./model-providers/openai/openai-image-generations/) — Image generation with DALL-E
- [openai-image-generations-multi](./model-providers/openai/openai-image-generations-multi/) — Multi-image generation
- [openai-image-edits](./model-providers/openai/openai-image-edits/) — Image editing with DALL-E
- [openai-image-variations](./model-providers/openai/openai-image-variations/) — Create image variations

#### Anthropic
- [anthropic-chat-completions](./model-providers/anthropic/anthropic-chat-completions/) — Chat with Claude models
- [anthropic-chat-completions-stream](./model-providers/anthropic/anthropic-chat-completions-stream/) — Streaming chat with Claude

#### xAI
- [xai-chat-completion](./model-providers/xai/xai-chat-completion/) — Chat with Grok models

#### Google Cloud
- [google-cloud-vision](./model-providers/google/google-cloud-vision/) — Image analysis with Google Cloud Vision API

#### ElevenLabs
- [elevenlabs-text-to-speech](./model-providers/elevenlabs/elevenlabs-text-to-speech/) — High-quality TTS

#### vLLM
- [vllm-chat-completion-stream](./model-providers/vllm/vllm-chat-completion-stream/) — Streaming chat via vLLM server
- [vllm-text-to-speech](./model-providers/vllm/vllm-text-to-speech/) — Text-to-speech with Qwen3-TTS via vLLM-Omni

### Local Model Tasks

Local model execution via HuggingFace, llama.cpp, vLLM, SGLang, or custom drivers. Each example sits at `model-tasks/<task>/<family>[/<driver>]/`. See [docs/supported-models.md](../docs/supported-models.md) for the full architecture/family matrix with checkpoints, hardware, and licenses.

#### chat-completion
- [beam/huggingface](./model-tasks/chat-completion/beam/huggingface/) — Reflection Beam 1.0
- [command-a/huggingface](./model-tasks/chat-completion/command-a/huggingface/) — Cohere Command A (CC-BY-NC-4.0)
- [deepseek-v4/vllm](./model-tasks/chat-completion/deepseek-v4/vllm/) — DeepSeek V4.1 Flash
- [flint/huggingface](./model-tasks/chat-completion/flint/huggingface/) — Recursive Flint
- [gemma4/huggingface](./model-tasks/chat-completion/gemma4/huggingface/) — Google Gemma 4
- [glm/huggingface](./model-tasks/chat-completion/glm/huggingface/) — Z.ai GLM 4.5 Air
- [gpt-oss/huggingface](./model-tasks/chat-completion/gpt-oss/huggingface/) — OpenAI gpt-oss
- [granite4/huggingface](./model-tasks/chat-completion/granite4/huggingface/) — IBM Granite 4.2
- [hermes4/huggingface](./model-tasks/chat-completion/hermes4/huggingface/) — Nous Hermes 4 (405B)
- [hy3/huggingface](./model-tasks/chat-completion/hy3/huggingface/) — Tencent Hy3
- [inkling/vllm](./model-tasks/chat-completion/inkling/vllm/) — Thinking Machines Inkling-Small
- [kimi-k2/vllm](./model-tasks/chat-completion/kimi-k2/vllm/) — MoonshotAI Kimi K2.6
- [lfm2/huggingface](./model-tasks/chat-completion/lfm2/huggingface/) — LiquidAI LFM2.5
- [ling/huggingface](./model-tasks/chat-completion/ling/huggingface/) — inclusionAI Ling 3.0 Flash
- [llama32-quantized/llamacpp](./model-tasks/chat-completion/llama32-quantized/llamacpp/) — Llama 3.2 (GGUF, llama.cpp)
- [llama4/huggingface](./model-tasks/chat-completion/llama4/huggingface/) — Meta Llama 4 Scout (gated)
- [longcat/huggingface](./model-tasks/chat-completion/longcat/huggingface/) — Meituan LongCat 2.0
- [mimo/vllm](./model-tasks/chat-completion/mimo/vllm/) — Xiaomi MiMo V2.6
- [minimax-m3/vllm](./model-tasks/chat-completion/minimax-m3/vllm/) — MiniMax M3
- [mistral-large/vllm](./model-tasks/chat-completion/mistral-large/vllm/) — Mistral Large 4
- [muse-spark/vllm](./model-tasks/chat-completion/muse-spark/vllm/) — Meta Muse Spark Open
- [nemotron3/huggingface](./model-tasks/chat-completion/nemotron3/huggingface/) — NVIDIA Nemotron 3 Super FP8
- [nex/huggingface](./model-tasks/chat-completion/nex/huggingface/) — Nex AGI Nex-N2.5 mini
- [phi4/huggingface](./model-tasks/chat-completion/phi4/huggingface/) — Microsoft Phi 4
- [qwen25/sglang](./model-tasks/chat-completion/qwen25/sglang/) — Qwen2.5 via SGLang
- [qwen25/sglang-stream](./model-tasks/chat-completion/qwen25/sglang-stream/) — Qwen2.5 streaming (SGLang)
- [qwen25/vllm](./model-tasks/chat-completion/qwen25/vllm/) — Qwen2.5 via vLLM
- [qwen25/vllm-stream](./model-tasks/chat-completion/qwen25/vllm-stream/) — Qwen2.5 streaming (vLLM)
- [qwen36-fp8/vllm-stream-vastai](./model-tasks/chat-completion/qwen36-fp8/vllm-stream-vastai/) — Qwen3.6 FP8 on Vast.ai
- [qwen36/huggingface-stream-vastai](./model-tasks/chat-completion/qwen36/huggingface-stream-vastai/) — Qwen3.6 HF on Vast.ai
- [reka-flash/huggingface](./model-tasks/chat-completion/reka-flash/huggingface/) — Reka Flash 3
- [smollm3/huggingface](./model-tasks/chat-completion/smollm3/huggingface/) — SmolLM3 chat
- [step/vllm](./model-tasks/chat-completion/step/vllm/) — StepFun Step 3.7 Flash
- [ternary-bonsai-quantized/llamacpp](./model-tasks/chat-completion/ternary-bonsai-quantized/llamacpp/) — Ternary Bonsai 2 (Q2_0 GGUF)
- [xing/huggingface](./model-tasks/chat-completion/xing/huggingface/) — XingChen Xing4.0

#### text-generation
- [llama-lora/huggingface](./model-tasks/text-generation/llama-lora/huggingface/) — Text generation with LoRA adapters
- [qwen2-quantized/llamacpp](./model-tasks/text-generation/qwen2-quantized/llamacpp/) — Qwen2 GGUF (llama.cpp)
- [qwen3/huggingface](./model-tasks/text-generation/qwen3/huggingface/) — Qwen3 via HuggingFace
- [qwen3/sglang](./model-tasks/text-generation/qwen3/sglang/) — Qwen3 via SGLang
- [qwen3/vllm](./model-tasks/text-generation/qwen3/vllm/) — Qwen3 via vLLM
- [smollm3/huggingface](./model-tasks/text-generation/smollm3/huggingface/) — SmolLM3 via HuggingFace
- [smollm3/sglang](./model-tasks/text-generation/smollm3/sglang/) — SmolLM3 via SGLang
- [smollm3/vllm](./model-tasks/text-generation/smollm3/vllm/) — SmolLM3 via vLLM

#### text-to-text
- [bart](./model-tasks/text-to-text/bart/) — Summarize text (BART)
- [bart-stream](./model-tasks/text-to-text/bart-stream/) — Summarize text streaming (BART)
- [m2m100](./model-tasks/text-to-text/m2m100/) — Translate text (M2M100)
- [m2m100-stream](./model-tasks/text-to-text/m2m100-stream/) — Translate text streaming (M2M100)
- [marian](./model-tasks/text-to-text/marian/) — Translate text (Marian)
- [mbart](./model-tasks/text-to-text/mbart/) — Translate text (mBART-50)
- [pegasus](./model-tasks/text-to-text/pegasus/) — Summarize text (PEGASUS)
- [t5](./model-tasks/text-to-text/t5/) — Instructed text-to-text (FLAN-T5)

#### text-embedding
- [arctic](./model-tasks/text-embedding/arctic/) — Snowflake Arctic Embed
- [bge](./model-tasks/text-embedding/bge/) — BAAI BGE
- [clip](./model-tasks/text-embedding/clip/) — CLIP (text side)
- [e5](./model-tasks/text-embedding/e5/) — Intfloat E5
- [granite](./model-tasks/text-embedding/granite/) — IBM Granite Embedding
- [gte](./model-tasks/text-embedding/gte/) — Alibaba GTE
- [jina](./model-tasks/text-embedding/jina/) — Jina v2
- [lfm2](./model-tasks/text-embedding/lfm2/) — LiquidAI LFM2.5 Encoder
- [modernbert](./model-tasks/text-embedding/modernbert/) — ModernBERT
- [nomic](./model-tasks/text-embedding/nomic/) — Nomic
- [nv-embed](./model-tasks/text-embedding/nv-embed/) — NVIDIA NV-Embed v2
- [qwen3-embedding](./model-tasks/text-embedding/qwen3-embedding/) — Qwen3-Embedding
- [sbert](./model-tasks/text-embedding/sbert/) — Sentence-Transformers (all-MiniLM)
- [sbert-quantized/llamacpp](./model-tasks/text-embedding/sbert-quantized/llamacpp/) — SBERT GGUF (llama.cpp)
- [sfr](./model-tasks/text-embedding/sfr/) — Salesforce SFR-Embedding-Mistral
- [siglip](./model-tasks/text-embedding/siglip/) — SigLIP (text side)
- [stella](./model-tasks/text-embedding/stella/) — NovaSearch Stella

#### text-classification
- [toxic-comment](./model-tasks/text-classification/toxic-comment/) — Toxic comment classifier
- [zero-shot-nli](./model-tasks/text-classification/zero-shot-nli/) — Zero-shot NLI classification

#### text-reranking
- [bge-reranker](./model-tasks/text-reranking/bge-reranker/) — BGE reranker v2-m3
- [cross-encoder-marco](./model-tasks/text-reranking/cross-encoder-marco/) — MS MARCO cross-encoder
- [gte-reranker](./model-tasks/text-reranking/gte-reranker/) — Alibaba GTE reranker
- [jina-reranker](./model-tasks/text-reranking/jina-reranker/) — Jina reranker v2
- [qwen3-reranker](./model-tasks/text-reranking/qwen3-reranker/) — Qwen3 reranker

#### typed-decision
- [clef](./model-tasks/typed-decision/clef/) — Cloudflare Clef
- [kev](./model-tasks/typed-decision/kev/) — Jared Palmer Kev-4B
- [laya](./model-tasks/typed-decision/laya/) — Convai Laya
- [nimble](./model-tasks/typed-decision/nimble/) — Bespoke Nimble-9B

#### audio-text-alignment
- [wav2vec2](./model-tasks/audio-text-alignment/wav2vec2/) — Wav2Vec2 CTC forced alignment

#### image-generation
- [flux](./model-tasks/image-generation/flux/) — FLUX.1-dev
- [flux-2](./model-tasks/image-generation/flux-2/) — FLUX.2-dev (gated)
- [flux-2-klein](./model-tasks/image-generation/flux-2-klein/) — FLUX.2 Klein
- [hunyuan-image](./model-tasks/image-generation/hunyuan-image/) — Tencent Hunyuan-Image
- [ming-image-design](./model-tasks/image-generation/ming-image-design/) — Ming-Image Design layout
- [ming-image-layer](./model-tasks/image-generation/ming-image-layer/) — Ming-Image multi-layer decompose
- [qwen-image](./model-tasks/image-generation/qwen-image/) — Qwen-Image 2.1
- [qwen-image-edit-2509](./model-tasks/image-generation/qwen-image-edit-2509/) — Qwen-Image-Edit 2509
- [qwen-image-pruna](./model-tasks/image-generation/qwen-image-pruna/) — Qwen-Image 2.1 + Pruna LoRA
- [sdxl](./model-tasks/image-generation/sdxl/) — Stable Diffusion XL

#### image-text-to-text
- [glm-ocr](./model-tasks/image-text-to-text/glm-ocr/) — GLM-OCR document VLM
- [idefics3](./model-tasks/image-text-to-text/idefics3/) — HuggingFaceM4 Idefics3
- [internvl](./model-tasks/image-text-to-text/internvl/) — OpenGVLab InternVL
- [lighton-ocr](./model-tasks/image-text-to-text/lighton-ocr/) — LightOnOCR-2
- [llava](./model-tasks/image-text-to-text/llava/) — LLaVA 1.5
- [llava-next](./model-tasks/image-text-to-text/llava-next/) — LLaVA-NeXT
- [muse-glimmer](./model-tasks/image-text-to-text/muse-glimmer/) — Meta Muse-Glimmer
- [olm-ocr/vllm](./model-tasks/image-text-to-text/olm-ocr/vllm/) — olmOCR via vLLM
- [qwen2-vl](./model-tasks/image-text-to-text/qwen2-vl/) — Qwen2-VL
- [qwen25-vl/huggingface](./model-tasks/image-text-to-text/qwen25-vl/huggingface/) — Qwen2.5-VL
- [qwen3-27b](./model-tasks/image-text-to-text/qwen3-27b/) — Qwen3.6-27B multimodal
- [reka-edge](./model-tasks/image-text-to-text/reka-edge/) — Reka Edge VLM
- [ui-tars](./model-tasks/image-text-to-text/ui-tars/) — ByteDance UI-TARS GUI agent

#### image-to-text
- [blip](./model-tasks/image-to-text/blip/) — BLIP captioning
- [blip2](./model-tasks/image-to-text/blip2/) — BLIP-2 Q-Former VQA
- [donut](./model-tasks/image-to-text/donut/) — Donut document VQA
- [git](./model-tasks/image-to-text/git/) — Microsoft GIT captioning
- [kosmos2](./model-tasks/image-to-text/kosmos2/) — Kosmos-2 grounded description
- [pix2struct](./model-tasks/image-to-text/pix2struct/) — Pix2Struct screenshot-to-text
- [rapidocr](./model-tasks/image-to-text/rapidocr/) — RapidOCR ONNX

#### image-embedding
- [clip](./model-tasks/image-embedding/clip/) — CLIP image embedding
- [dinov2](./model-tasks/image-embedding/dinov2/) — DINOv2 self-supervised
- [nemotron-embed-vl](./model-tasks/image-embedding/nemotron-embed-vl/) — NVIDIA Llama Nemotron VL
- [siglip](./model-tasks/image-embedding/siglip/) — SigLIP image embedding

#### image-background-removal
- [ben2](./model-tasks/image-background-removal/ben2/) — BEN2 ONNX
- [birefnet](./model-tasks/image-background-removal/birefnet/) — BiRefNet Lite ONNX
- [birefnet-full](./model-tasks/image-background-removal/birefnet-full/) — BiRefNet full HF

#### image-segmentation
- [sam](./model-tasks/image-segmentation/sam/) — Segment Anything (SAM 2)

#### image-upscaling
- [esrgan](./model-tasks/image-upscaling/esrgan/) — ESRGAN
- [hat](./model-tasks/image-upscaling/hat/) — HAT Sharper ONNX
- [ldsr](./model-tasks/image-upscaling/ldsr/) — Latent Diffusion SR
- [real-esrgan](./model-tasks/image-upscaling/real-esrgan/) — Real-ESRGAN
- [swinir](./model-tasks/image-upscaling/swinir/) — SwinIR

#### image-edge-detection
- [hed](./model-tasks/image-edge-detection/hed/) — HED soft-edge
- [lineart](./model-tasks/image-edge-detection/lineart/) — Lineart (realistic/coarse)
- [pidinet](./model-tasks/image-edge-detection/pidinet/) — PiDiNet soft-edge

#### image-deblurring
- [hi-diff](./model-tasks/image-deblurring/hi-diff/) — HI-Diff diffusion deblurring
- [misc-filter](./model-tasks/image-deblurring/misc-filter/) — Classical filter deblurring

#### image-text-scoring
- [clip](./model-tasks/image-text-scoring/clip/) — CLIPScore pairwise/rank
- [siglip](./model-tasks/image-text-scoring/siglip/) — SigLIP score pairwise/rank

#### image-to-3d
- [anigen](./model-tasks/image-to-3d/anigen/) — AniGen rigged mesh
- [hi3d](./model-tasks/image-to-3d/hi3d/) — Hi3D v1.0 refinement
- [pixal3d](./model-tasks/image-to-3d/pixal3d/) — Pixal3D single image
- [pixal3d-mv](./model-tasks/image-to-3d/pixal3d-mv/) — Pixal3D multi-view
- [triposplat](./model-tasks/image-to-3d/triposplat/) — TripoSplat Gaussian splat
- [world-mirror](./model-tasks/image-to-3d/world-mirror/) — HunyuanWorld-Mirror 2.0

#### depth-estimation
- [depth-anything](./model-tasks/depth-estimation/depth-anything/) — Depth Anything V2
- [dpt](./model-tasks/depth-estimation/dpt/) — Intel DPT

#### object-detection / object-tracking
- [object-detection/yolo](./model-tasks/object-detection/yolo/) — YOLO object detection
- [object-tracking/yolo](./model-tasks/object-tracking/yolo/) — YOLO + ByteTrack/BoT-SORT

#### face-detection
- [blazeface](./model-tasks/face-detection/blazeface/) — MediaPipe BlazeFace
- [insightface](./model-tasks/face-detection/insightface/) — InsightFace antelopev2
- [yolo](./model-tasks/face-detection/yolo/) — YOLO face detector

#### face-embedding
- [dlib](./model-tasks/face-embedding/dlib/) — dlib ResNet (schema-only)
- [facenet](./model-tasks/face-embedding/facenet/) — facenet-pytorch (schema-only)
- [insightface](./model-tasks/face-embedding/insightface/) — InsightFace antelopev2

#### face-swap / face-tracking / face-emotion
- [face-swap/insightface](./model-tasks/face-swap/insightface/) — InSwapper via InsightFace
- [face-tracking/insightface](./model-tasks/face-tracking/insightface/) — InsightFace face tracking
- [face-tracking/yolo](./model-tasks/face-tracking/yolo/) — YOLO face tracking
- [face-emotion-classification/hsemotion](./model-tasks/face-emotion-classification/hsemotion/) — HSEmotion

#### pose / hand
- [pose-detection/blazepose](./model-tasks/pose-detection/blazepose/) — MediaPipe BlazePose
- [pose-detection/yolo](./model-tasks/pose-detection/yolo/) — YOLO pose
- [pose-tracking/yolo](./model-tasks/pose-tracking/yolo/) — YOLOv8-pose + ByteTrack
- [hand-detection/blazehand](./model-tasks/hand-detection/blazehand/) — MediaPipe Hand Landmarker

#### active-speaker-detection / human-mesh-recovery
- [active-speaker-detection/light-asd](./model-tasks/active-speaker-detection/light-asd/) — Light-ASD
- [human-mesh-recovery/gvhmr](./model-tasks/human-mesh-recovery/gvhmr/) — GVHMR temporal SMPL-X
- [human-mesh-recovery/hmr2](./model-tasks/human-mesh-recovery/hmr2/) — HMR2 single-image SMPL

#### speech-to-text
- [crisper-whisper](./model-tasks/speech-to-text/crisper-whisper/) — CrisperWhisper 2.0 verbatim
- [faster-whisper](./model-tasks/speech-to-text/faster-whisper/) — Faster-Whisper CT2
- [fun-asr](./model-tasks/speech-to-text/fun-asr/) — Fun-ASR with VAD + punctuation
- [vibevoice](./model-tasks/speech-to-text/vibevoice/) — VibeVoice-ASR long-form
- [vibevoice-streaming](./model-tasks/speech-to-text/vibevoice-streaming/) — VibeVoice-ASR streaming
- [voxtral](./model-tasks/speech-to-text/voxtral/) — Mistral Voxtral (gated)
- [whisper](./model-tasks/speech-to-text/whisper/) — Whisper large-v3-turbo

#### text-to-speech
- [chatterbox](./model-tasks/text-to-speech/chatterbox/) — ResembleAI Chatterbox TTS
- [cosyvoice-clone](./model-tasks/text-to-speech/cosyvoice-clone/) — CosyVoice2 zero-shot cloning
- [fireredtts3-clone](./model-tasks/text-to-speech/fireredtts3-clone/) — FireRedTTS3-Base cloning
- [fireredtts3-design](./model-tasks/text-to-speech/fireredtts3-design/) — FireRedTTS3-Instruct design
- [fireredtts3-edit](./model-tasks/text-to-speech/fireredtts3-edit/) — FireRedTTS3-Instruct speech editing
- [kokoro](./model-tasks/text-to-speech/kokoro/) — Kokoro 82M
- [luxtts-clone](./model-tasks/text-to-speech/luxtts-clone/) — LuxTTS ZipVoice cloning
- [qwen-tts-clone](./model-tasks/text-to-speech/qwen-tts-clone/) — Qwen3-TTS voice cloning
- [qwen-tts-design](./model-tasks/text-to-speech/qwen-tts-design/) — Qwen3-TTS voice design
- [qwen-tts-generate](./model-tasks/text-to-speech/qwen-tts-generate/) — Qwen3-TTS preset voice
- [supertonic](./model-tasks/text-to-speech/supertonic/) — Supertonic 3
- [tada-clone](./model-tasks/text-to-speech/tada-clone/) — HumeAI TADA cloning

#### voice / speaker
- [voice-activity-detection/silero](./model-tasks/voice-activity-detection/silero/) — Silero VAD
- [voice-embedding/pyannote](./model-tasks/voice-embedding/pyannote/) — pyannote.audio speaker embedding
- [speaker-diarization/pyannote](./model-tasks/speaker-diarization/pyannote/) — pyannote diarization 3.1
- [speaker-diarization/nemotron](./model-tasks/speaker-diarization/nemotron/) — NVIDIA Nemotron 3 Diarization
- [audio-source-separation/sam-audio](./model-tasks/audio-source-separation/sam-audio/) — SAM-Audio segmentation

#### music
- [music-generation/ace-step](./model-tasks/music-generation/ace-step/) — ACE-Step 1.5
- [music-generation/midi-ddsp](./model-tasks/music-generation/midi-ddsp/) — MIDI-DDSP synthesis
- [music-generation/minimax-music3](./model-tasks/music-generation/minimax-music3/) — MiniMax-Music3
- [music-generation/yue2](./model-tasks/music-generation/yue2/) — YuE2 full-song
- [music-source-separation/demucs](./model-tasks/music-source-separation/demucs/) — Demucs v4
- [music-source-separation/mdx-net](./model-tasks/music-source-separation/mdx-net/) — UVR-MDX-Net
- [music-source-separation/mdx23c-drumsep](./model-tasks/music-source-separation/mdx23c-drumsep/) — MDX23C drumsep
- [music-source-separation/mel-band-roformer](./model-tasks/music-source-separation/mel-band-roformer/) — Mel-Band RoFormer vocal
- [music-transcription/basic-pitch](./model-tasks/music-transcription/basic-pitch/) — Spotify Basic Pitch
- [music-transcription/game](./model-tasks/music-transcription/game/) — openvpi GAME vocal transcription
- [music-transcription/piano-transcription](./model-tasks/music-transcription/piano-transcription/) — High-resolution piano transcription
- [music-beat-tracking/beat-this](./model-tasks/music-beat-tracking/beat-this/) — Beat This!
- [music-embedding/sampleid](./model-tasks/music-embedding/sampleid/) — Sony Sample ID
- [music-pitch-estimation/pesto](./model-tasks/music-pitch-estimation/pesto/) — PESTO self-supervised pitch
- [music-performance/virtuoso-net](./model-tasks/music-performance/virtuoso-net/) — VirtuosoNet expressive piano

#### video
- [video-embedding/videomae](./model-tasks/video-embedding/videomae/) — VideoMAE
- [video-embedding/xclip](./model-tasks/video-embedding/xclip/) — X-CLIP
- [video-text-scoring/xclip](./model-tasks/video-text-scoring/xclip/) — X-CLIP video-text scoring
- [video-to-video/animatediff](./model-tasks/video-to-video/animatediff/) — AnimateDiff (SD 1.5)
- [video-to-video/minimax-h3](./model-tasks/video-to-video/minimax-h3/) — MiniMax-H3 ref2va
- [video-to-video/wan-animate](./model-tasks/video-to-video/wan-animate/) — Wan-Animate 14B
- [image-to-video/minimax-h3](./model-tasks/image-to-video/minimax-h3/) — MiniMax-H3 I2V
- [image-to-video/minimax-h3-runpod](./model-tasks/image-to-video/minimax-h3-runpod/) — MiniMax-H3 I2V on RunPod
- [image-to-video/pi-h3](./model-tasks/image-to-video/pi-h3/) — pi-H3 I2V
- [image-to-video/wan](./model-tasks/image-to-video/wan/) — Wan 2.2 I2V
- [text-to-video/minimax-h3](./model-tasks/text-to-video/minimax-h3/) — MiniMax-H3 T2V
- [text-to-video/minimax-h3-runpod](./model-tasks/text-to-video/minimax-h3-runpod/) — MiniMax-H3 T2V on RunPod
- [text-to-video/minimax-h3-turbo](./model-tasks/text-to-video/minimax-h3-turbo/) — MiniMax-H3 T2V turbo
- [text-to-video/pi-h3](./model-tasks/text-to-video/pi-h3/) — pi-H3 T2V
- [text-to-video/wan](./model-tasks/text-to-video/wan/) — Wan 2.2 T2V
- [shot-boundary-detection/transnetv2](./model-tasks/shot-boundary-detection/transnetv2/) — TransNetV2 shot boundaries

#### avatar / lip sync
- [lip-sync/latentsync](./model-tasks/lip-sync/latentsync/) — LatentSync
- [lip-sync/musetalk](./model-tasks/lip-sync/musetalk/) — MuseTalk
- [lip-sync/wav2lip](./model-tasks/lip-sync/wav2lip/) — Wav2Lip
- [talking-head/echomimic](./model-tasks/talking-head/echomimic/) — EchoMimic portrait/half-body
- [talking-head/float](./model-tasks/talking-head/float/) — Float emotion-conditioned
- [talking-head/hallo2](./model-tasks/talking-head/hallo2/) — Hallo2 high-resolution
- [talking-head/hallo3](./model-tasks/talking-head/hallo3/) — Hallo3 DiT (CogVideoX-5B)
- [talking-head/sadtalker](./model-tasks/talking-head/sadtalker/) — SadTalker
- [talking-head/sonic](./model-tasks/talking-head/sonic/) — Sonic
- [motion-generation/kimodo](./model-tasks/motion-generation/kimodo/) — Kimodo motion generation

### Agents

Autonomous agents with ReAct loops and tool use.

- [code-reviewer](./agents/code-reviewer/) — Automated code review agent
- [design-md-generator](./agents/design-md-generator/) — Generate DESIGN.md from website analysis
- [disk-analyzer](./agents/disk-analyzer/) — Disk usage analysis agent
- [human-in-the-loop](./agents/human-in-the-loop/) — Approval gates for dangerous operations
- [kpop-fancam-collector](./agents/kpop-fancam-collector/) — K-pop fancam discovery/collection agent
- [multi-tool](./agents/multi-tool/) — Multi-tool agent demonstration
- [rag-assistant](./agents/rag-assistant/) — RAG-based knowledge base Q&A
- [web-page-analyzer](./agents/web-page-analyzer/) — Web page content analysis
- [web-researcher](./agents/web-researcher/) — Autonomous web research agent
- [web3-airdrop-hunter](./agents/web3-airdrop-hunter/) — Web3 airdrop discovery agent

### Showcase

End-to-end pipelines combining multiple components.

- [analyze-disk-usage](./showcases/analyze-disk-usage/) — Collect disk usage → GPT-4o analysis
- [make-inspiring-quote-voice](./showcases/make-inspiring-quote-voice/) — Generate a quote → convert to speech
- [find-person-scenes](./showcases/find-person-scenes/) — Locate a target person's scenes in a video via face embedding
- [vibevoice-realtime-tts](./showcases/vibevoice-realtime-tts/) — Real-time WebSocket TTS with Microsoft VibeVoice
- [upscale-video](./showcases/upscale-video/) — Frame-by-frame super-resolution upscaling of a video (preserves audio)
- [echo-server](./showcases/echo-server/) — Minimal HTTP echo server

### Media Processing

Audio, video, and image processing components.

#### Audio
- [audio-extractor](./media-processing/audio-extractor/) — Extract audio from video files
- [audio-feature-extractor](./media-processing/audio-feature-extractor/) — Extract spectrum/waveform features
- [audio-analyzer](./media-processing/audio-analyzer/) — Inspect loudness, peak, gain, silence, energy
- [audio-capture](./media-processing/audio-capture/) — Capture microphone or system loopback as an AAC stream
- [audio-clipper](./media-processing/audio-clipper/) — Lossless time-range cutting via ffmpeg
- [audio-mixer](./media-processing/audio-mixer/) — Mix multiple audio sources with ffmpeg
- [audio-normalizer](./media-processing/audio-normalizer/) — LUFS loudness normalization with true-peak ceiling
- [audio-processor](./media-processing/audio-processor/) — DSP chain (EQ, dynamics, spatial, effects)
- [audio-silence-detector](./media-processing/audio-silence-detector/) — Locate silent regions with ffmpeg `silencedetect`
- [audio-spectrum-to-video](./media-processing/audio-spectrum-to-video/) — Render audio as an equalizer-style MP4
- [audio-synchronizer](./media-processing/audio-synchronizer/) — Compute time offsets between multi-source recordings
- [music-analyzer](./media-processing/music-analyzer/) — Extract rhythm/tonality/spectral properties
- [music-segment-detector](./media-processing/music-segment-detector/) — Find intro/verse/chorus segment boundaries
- [speech-to-text-with-correction](./media-processing/speech-to-text-with-correction/) — Whisper STT aligned to a reference transcript
- [speech-to-text-with-vad](./media-processing/speech-to-text-with-vad/) — Whisper STT with Silero VAD pre-segmentation
- [voice-silence-remover](./media-processing/voice-silence-remover/) — Drop silence/noise from voice via Silero VAD + clipper

#### Video
- [video-converter](./media-processing/video-converter/) — Video format/codec conversion
- [video-scene-detector](./media-processing/video-scene-detector/) — Detect scene changes in videos
- [video-scene-splitter](./media-processing/video-scene-splitter/) — Detect and save each scene as its own file
- [video-capture](./media-processing/video-capture/) — Capture the local camera as a fragmented MP4 stream
- [video-clipper](./media-processing/video-clipper/) — Lossless time-range cutting via ffmpeg
- [video-mixer](./media-processing/video-mixer/) — Composite multiple videos with ffmpeg
- [video-playback](./media-processing/video-playback/) — Play a video in an OS-native window via ffplay
- [video-processor](./media-processing/video-processor/) — Per-frame resize/crop/pad/flip/rotate
- [video-silence-remover](./media-processing/video-silence-remover/) — Drop silence/noise from video via Silero VAD + clipper
- [video-dubbing](./media-processing/video-dubbing/) — End-to-end dubbing (Whisper → translate → TTS → Wav2Lip)
- [video-to-gif](./media-processing/video-to-gif/) — Convert a video (or a clip) to an animated GIF
- [screen-capture](./media-processing/screen-capture/) — Capture the display/region/mic as continuous streams
- [youtube-downloader](./media-processing/youtube-downloader/) — Download YouTube videos with cookie-based auth
- [face-mosaic](./media-processing/face-mosaic/) — Pixelate/blur faces in a video (streaming, preserves audio)
- [pose-skeleton-overlay](./media-processing/pose-skeleton-overlay/) — Overlay YOLOv8-pose skeletons on every video frame
- [nsfw-mosaic](./media-processing/nsfw-mosaic/) — Pixelate/blur NSFW regions in a video (streaming, preserves audio)

#### Image
- [image-processor](./media-processing/image-processor/) — Resize, crop, rotate, filter, adjust
- [image-processor-dual-input](./media-processing/image-processor-dual-input/) — Image processing from URL + upload
- [face-gender-annotate](./media-processing/face-gender-annotate/) — Draw male/female-colored face bounding boxes
- [nsfw-annotate](./media-processing/nsfw-annotate/) — Draw labelled bounding boxes over NSFW detections
- [pose-brightness-sweep](./media-processing/pose-brightness-sweep/) — Compare YOLO-pose across brightness variants
- [html-animation-to-video](./media-processing/html-animation-to-video/) — Render an HTML animation to MP4

#### Metadata / 3D
- [media-inspector](./media-processing/media-inspector/) — Read metadata via ffprobe + exiftool
- [model-3d-converter](./media-processing/model-3d-converter/) — Convert between 3D asset formats

### Media Broadcast

Live broadcasting pipelines.

- [youtube-live](./media-broadcast/youtube-live/) — Continuous YouTube Live RTMP broadcasting driven by a shared data queue

### Web Automation

- [web-scraper](./web-automation/web-scraper/) — Web scraping with CSS/XPath selectors
- [web-browser](./web-automation/web-browser/) — Headless browser automation with CAPTCHA handling
- [capture-youtube-video](./web-automation/capture-youtube-video/) — Record YouTube playback via browser

### Text Processing

- [split-text](./text-processing/split-text/) — Text chunking with configurable overlap
- [load-document](./text-processing/load-document/) — Load and chunk PDF/DOCX/HTML documents (Docling, pypdf)

### Data Streaming

Streaming inputs/outputs.

- [video-to-frames](./data-streaming/video-to-frames/) — Stream video frames
- [video-to-frames-bulk](./data-streaming/video-to-frames-bulk/) — Stream frames across all videos in a directory
- [youtube-live-chat](./data-streaming/youtube-live-chat/) — Stream YouTube live chat messages
- [data-queue-basic](./data-streaming/data-queue-basic/) — Producer/consumer via a shared `data-queue`
- [data-queue-audio-playback](./data-streaming/data-queue-audio-playback/) — Cross-workflow queued audio playback
- [sentence-splitter](./data-streaming/sentence-splitter/) — Pipe an OpenAI stream through a sentence splitter
- [llm-streaming-voice](./data-streaming/llm-streaming-voice/) — End-to-end LLM → sentence-splitter → TTS → queued playback

### Job Flow

Workflow control patterns.

#### Conditional Routing
- [conditional-routing/if](./job-flow/conditional-routing/if/) — `if` condition routing
- [conditional-routing/switch](./job-flow/conditional-routing/switch/) — `switch` routing
- [conditional-routing/random](./job-flow/conditional-routing/random/) — Random routing
- [canary-rollout](./job-flow/canary-rollout/) — Session-sticky random routing for canary releases

#### Job Lifecycle
- [hook](./job-flow/hook/) — Before/after Python hooks
- [interrupt](./job-flow/interrupt/) — Human-in-the-loop approval gate

### Workflow Queue

Distributed workflow execution via a Redis queue.

- [non-stream](./workflow-queue/non-stream/) — Basic dispatcher/subscriber pattern
- [stream](./workflow-queue/stream/) — Streaming output via Redis Streams and SSE

### MCP Servers

Building MCP (Model Context Protocol) servers with model-compose.

- [korea-dart-mcp](./mcp-servers/korea-dart-mcp/) — MCP server exposing Korea DART filings
- [slack-bot](./mcp-servers/slack-bot/) — MCP server backing a Slack bot
- [audio-processor-mcp](./mcp-servers/audio-processor-mcp/) — MCP server exposing DSP audio effects over stdio

### Integrations

External infrastructure integrations.

#### Channels
- [channels/telegram](./integrations/channels/telegram/) — Telegram bot with webhook

#### Vector Stores
- [vector-store/chroma](./integrations/vector-store/chroma/) — ChromaDB
- [vector-store/milvus](./integrations/vector-store/milvus/) — Milvus

#### Graph Stores
- [graph-store/neo4j](./integrations/graph-store/neo4j/) — Neo4j
- [graph-store/arangodb](./integrations/graph-store/arangodb/) — ArangoDB

#### Key-Value Stores
- [key-value-store/redis](./integrations/key-value-store/redis/) — Redis
- [key-value-store/memory](./integrations/key-value-store/memory/) — In-memory key-value store
- [key-value-store/sqlite](./integrations/key-value-store/sqlite/) — SQLite key-value store

#### Search Engines
- [search-engine/sqlite](./integrations/search-engine/sqlite/) — SQLite FTS

#### Datasets
- [datasets/huggingface](./integrations/datasets/huggingface/) — HuggingFace datasets

#### Gateway (Tunnels)
- [gateway/http-tunnel/ngrok](./integrations/gateway/http-tunnel/ngrok/) — ngrok HTTP tunnel
- [gateway/http-tunnel/cloudflare](./integrations/gateway/http-tunnel/cloudflare/) — Cloudflare tunnel
- [gateway/http-tunnel/cloudflare-named](./integrations/gateway/http-tunnel/cloudflare-named/) — Cloudflare named tunnel
- [gateway/ssh-tunnel](./integrations/gateway/ssh-tunnel/) — SSH remote port forwarding

### Runtime

Component execution runtimes.

- [process](./runtime/process/) — Native process
- [embedded](./runtime/embedded/) — Embedded in the controller process
- [virtualenv-python](./runtime/virtualenv-python/) — Python virtualenv
- [virtualenv-pyenv](./runtime/virtualenv-pyenv/) — pyenv-managed virtualenv
- [docker-shell](./runtime/docker-shell/) — Shell command in a Docker container
- [docker-model](./runtime/docker-model/) — Local model in a Docker container
- [docker-custom-image](./runtime/docker-custom-image/) — Custom Docker image build
- [docker-nginx](./runtime/docker-nginx/) — Static file server via Nginx container
- [apple-container](./runtime/apple-container/) — Apple Container runtime

---

## 🚀 Next Steps

1. Browse the categories that match your use case
2. Copy an example as a starting point for your project
3. Modify `model-compose.yml` to fit your needs
4. Refer to the [User Guide](../docs/user-guide/) for detailed documentation

---

## 🤝 Contributing Examples

Have a useful example to share?

1. Create a new directory under the matching category in `examples/`
2. Add a `model-compose.yml` file
3. Add `README.md`, `README.ko.md`, and `README.zh-cn.md` following the style of neighboring examples
4. Update this index
5. Submit a pull request

---

## 📚 Additional Resources

- [User Guide](../docs/user-guide/) — Comprehensive documentation
- [GitHub Repository](https://github.com/hanyeol/model-compose) — Source code and issues

---

## 📖 Other Languages

- **🇰🇷 한국어**: [한국어 사용자 가이드](README.ko.md)
- **🇨🇳 简体中文**: [简体中文用户指南](README.zh-cn.md)

---

**Happy Composing! 🎉**
