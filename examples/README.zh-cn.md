# Model-Compose 示例

本目录包含演示 model-compose 各种功能和用例的实用示例。每个示例都包含一个可直接运行的 `model-compose.yml` 配置文件以及各语言版本的 README。

## 📋 快速开始

运行任意示例：

```bash
cd examples/<category>/<example-name>
model-compose up
```

或直接运行特定工作流：

```bash
cd examples/<category>/<example-name>
model-compose run <workflow-name> --input '{"key": "value"}'
```

---

## 📂 示例结构

每个示例目录通常包含：

```
example-name/
├── model-compose.yml       # 主配置文件
├── README.md               # 英文文档
├── README.ko.md            # 韩文文档
├── README.zh-cn.md         # 简体中文文档
└── .env.sample             # 环境变量模板（可选）
```

---

## 🔑 环境变量

许多示例需要 API 密钥。请在示例目录中创建 `.env` 文件：

```bash
# OpenAI 示例
OPENAI_API_KEY=your-api-key

# Anthropic 示例
ANTHROPIC_API_KEY=your-api-key

# xAI 示例
XAI_API_KEY=your-api-key

# ElevenLabs 示例
ELEVENLABS_API_KEY=your-api-key

# HuggingFace 示例
HUGGINGFACE_TOKEN=your-token-here
```

---

## 🗂️ 分类

示例按照以下顶层分类组织：

| 分类 | 涵盖内容 |
|---|---|
| [`model-providers/`](./model-providers/) | 外部模型 API（OpenAI, Anthropic, xAI, Google, ElevenLabs, vLLM） |
| [`model-tasks/`](./model-tasks/) | 本地模型任务（chat, embedding, TTS, vision 等）—— HuggingFace / llama.cpp / vLLM |
| [`model-pipelines/`](./model-pipelines/) | 多任务模型管道（如 TTS → STT 往返） |
| [`agents/`](./agents/) | 使用 ReAct 循环和工具调用的自主智能体 |
| [`showcases/`](./showcases/) | 组合多个组件的端到端管道 |
| [`media-processing/`](./media-processing/) | 音频、视频、图像处理组件 |
| [`media-broadcast/`](./media-broadcast/) | 直播管道（RTMP、YouTube Live） |
| [`web-automation/`](./web-automation/) | 网页抓取和浏览器自动化 |
| [`text-processing/`](./text-processing/) | 文本分割和预处理 |
| [`data-streaming/`](./data-streaming/) | 流式输入/输出（帧、实时聊天） |
| [`job-flow/`](./job-flow/) | 工作流控制：条件路由、hook、interrupt |
| [`workflow-queue/`](./workflow-queue/) | 基于队列的分布式工作流执行 |
| [`mcp-servers/`](./mcp-servers/) | 构建 MCP（Model Context Protocol）服务器 |
| [`integrations/`](./integrations/) | 外部基础设施（channels, stores, search, datasets, gateway） |
| [`runtime/`](./runtime/) | 组件执行运行时（Docker, Apple Container, virtualenv 等） |

---

## 🎯 按分类浏览示例

### Model Providers

通过 HTTP 客户端访问的外部模型 API。

#### OpenAI
- [openai-chat-completions](./model-providers/openai/openai-chat-completions/) — 与 GPT 模型对话
- [openai-chat-completions-stream](./model-providers/openai/openai-chat-completions-stream/) — 流式对话响应
- [openai-audio-speech](./model-providers/openai/openai-audio-speech/) — 使用 OpenAI TTS 的文本转语音
- [openai-audio-transciptions](./model-providers/openai/openai-audio-transciptions/) — 音频转录（Whisper）
- [openai-image-generations](./model-providers/openai/openai-image-generations/) — 使用 DALL-E 生成图像
- [openai-image-generations-multi](./model-providers/openai/openai-image-generations-multi/) — 多图像生成
- [openai-image-edits](./model-providers/openai/openai-image-edits/) — 使用 DALL-E 编辑图像
- [openai-image-variations](./model-providers/openai/openai-image-variations/) — 创建图像变体

#### Anthropic
- [anthropic-chat-completions](./model-providers/anthropic/anthropic-chat-completions/) — 与 Claude 模型对话
- [anthropic-chat-completions-stream](./model-providers/anthropic/anthropic-chat-completions-stream/) — 使用 Claude 的流式对话

#### xAI
- [xai-chat-completion](./model-providers/xai/xai-chat-completion/) — 与 Grok 模型对话

#### Google Cloud
- [google-cloud-vision](./model-providers/google/google-cloud-vision/) — 使用 Google Cloud Vision API 分析图像

#### ElevenLabs
- [elevenlabs-text-to-speech](./model-providers/elevenlabs/elevenlabs-text-to-speech/) — 高质量 TTS

#### vLLM
- [vllm-chat-completion-stream](./model-providers/vllm/vllm-chat-completion-stream/) — 通过 vLLM 服务器的流式对话
- [vllm-text-to-speech](./model-providers/vllm/vllm-text-to-speech/) — 通过 vLLM-Omni 的 Qwen3-TTS 语音合成

### 本地模型任务

通过 HuggingFace、llama.cpp、vLLM、SGLang 或自定义驱动执行本地模型。每个示例位于 `model-tasks/<task>/<family>[/<driver>]/`。完整的架构/系列矩阵（包含检查点、硬件和许可证）请参见 [docs/supported-models.md](../docs/supported-models.md)。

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
- [llama4/huggingface](./model-tasks/chat-completion/llama4/huggingface/) — Meta Llama 4 Scout (需要授权)
- [longcat/huggingface](./model-tasks/chat-completion/longcat/huggingface/) — Meituan LongCat 2.0
- [mimo/vllm](./model-tasks/chat-completion/mimo/vllm/) — Xiaomi MiMo V2.6
- [minimax-m3/vllm](./model-tasks/chat-completion/minimax-m3/vllm/) — MiniMax M3
- [mistral-large/vllm](./model-tasks/chat-completion/mistral-large/vllm/) — Mistral Large 4
- [muse-spark/vllm](./model-tasks/chat-completion/muse-spark/vllm/) — Meta Muse Spark Open
- [nemotron3/huggingface](./model-tasks/chat-completion/nemotron3/huggingface/) — NVIDIA Nemotron 3 Super FP8
- [nex/huggingface](./model-tasks/chat-completion/nex/huggingface/) — Nex AGI Nex-N2.5 mini
- [phi4/huggingface](./model-tasks/chat-completion/phi4/huggingface/) — Microsoft Phi 4
- [qwen25/sglang](./model-tasks/chat-completion/qwen25/sglang/) — 通过 SGLang 运行 Qwen2.5
- [qwen25/sglang-stream](./model-tasks/chat-completion/qwen25/sglang-stream/) — Qwen2.5 流式 (SGLang)
- [qwen25/vllm](./model-tasks/chat-completion/qwen25/vllm/) — 通过 vLLM 运行 Qwen2.5
- [qwen25/vllm-stream](./model-tasks/chat-completion/qwen25/vllm-stream/) — Qwen2.5 流式 (vLLM)
- [qwen36-fp8/vllm-stream-vastai](./model-tasks/chat-completion/qwen36-fp8/vllm-stream-vastai/) — 在 Vast.ai 上运行 Qwen3.6 FP8
- [qwen36/huggingface-stream-vastai](./model-tasks/chat-completion/qwen36/huggingface-stream-vastai/) — 在 Vast.ai 上运行 Qwen3.6 HF
- [reka-flash/huggingface](./model-tasks/chat-completion/reka-flash/huggingface/) — Reka Flash 3
- [smollm3/huggingface](./model-tasks/chat-completion/smollm3/huggingface/) — SmolLM3 对话
- [step/vllm](./model-tasks/chat-completion/step/vllm/) — StepFun Step 3.7 Flash
- [ternary-bonsai-quantized/llamacpp](./model-tasks/chat-completion/ternary-bonsai-quantized/llamacpp/) — Ternary Bonsai 2 (Q2_0 GGUF)
- [xing/huggingface](./model-tasks/chat-completion/xing/huggingface/) — XingChen Xing4.0

#### text-generation
- [llama-lora/huggingface](./model-tasks/text-generation/llama-lora/huggingface/) — 基于 LoRA 适配器的文本生成
- [qwen2-quantized/llamacpp](./model-tasks/text-generation/qwen2-quantized/llamacpp/) — Qwen2 GGUF (llama.cpp)
- [qwen3/huggingface](./model-tasks/text-generation/qwen3/huggingface/) — 通过 HuggingFace 运行 Qwen3
- [qwen3/sglang](./model-tasks/text-generation/qwen3/sglang/) — 通过 SGLang 运行 Qwen3
- [qwen3/vllm](./model-tasks/text-generation/qwen3/vllm/) — 通过 vLLM 运行 Qwen3
- [smollm3/huggingface](./model-tasks/text-generation/smollm3/huggingface/) — 通过 HuggingFace 运行 SmolLM3
- [smollm3/sglang](./model-tasks/text-generation/smollm3/sglang/) — 通过 SGLang 运行 SmolLM3
- [smollm3/vllm](./model-tasks/text-generation/smollm3/vllm/) — 通过 vLLM 运行 SmolLM3

#### text-to-text
- [bart](./model-tasks/text-to-text/bart/) — 文本摘要 (BART)
- [bart-stream](./model-tasks/text-to-text/bart-stream/) — 流式文本摘要 (BART)
- [m2m100](./model-tasks/text-to-text/m2m100/) — 文本翻译 (M2M100)
- [m2m100-stream](./model-tasks/text-to-text/m2m100-stream/) — 流式文本翻译 (M2M100)
- [marian](./model-tasks/text-to-text/marian/) — 文本翻译 (Marian)
- [mbart](./model-tasks/text-to-text/mbart/) — 文本翻译 (mBART-50)
- [pegasus](./model-tasks/text-to-text/pegasus/) — 文本摘要 (PEGASUS)
- [t5](./model-tasks/text-to-text/t5/) — 指令式文本到文本 (FLAN-T5)

#### text-embedding
- [arctic](./model-tasks/text-embedding/arctic/) — Snowflake Arctic Embed
- [bge](./model-tasks/text-embedding/bge/) — BAAI BGE
- [clip](./model-tasks/text-embedding/clip/) — CLIP (文本侧)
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
- [siglip](./model-tasks/text-embedding/siglip/) — SigLIP (文本侧)
- [stella](./model-tasks/text-embedding/stella/) — NovaSearch Stella

#### text-classification
- [toxic-comment](./model-tasks/text-classification/toxic-comment/) — 有害评论分类器
- [zero-shot-nli](./model-tasks/text-classification/zero-shot-nli/) — 零样本 NLI 分类

#### text-reranking
- [bge-reranker](./model-tasks/text-reranking/bge-reranker/) — BGE reranker v2-m3
- [cross-encoder-marco](./model-tasks/text-reranking/cross-encoder-marco/) — MS MARCO 交叉编码器
- [gte-reranker](./model-tasks/text-reranking/gte-reranker/) — Alibaba GTE reranker
- [jina-reranker](./model-tasks/text-reranking/jina-reranker/) — Jina reranker v2
- [qwen3-reranker](./model-tasks/text-reranking/qwen3-reranker/) — Qwen3 reranker

#### typed-decision
- [clef](./model-tasks/typed-decision/clef/) — Cloudflare Clef
- [kev](./model-tasks/typed-decision/kev/) — Jared Palmer Kev-4B
- [laya](./model-tasks/typed-decision/laya/) — Convai Laya
- [nimble](./model-tasks/typed-decision/nimble/) — Bespoke Nimble-9B

#### audio-text-alignment
- [wav2vec2](./model-tasks/audio-text-alignment/wav2vec2/) — Wav2Vec2 CTC 强制对齐

#### image-generation
- [flux](./model-tasks/image-generation/flux/) — FLUX.1-dev
- [flux-2](./model-tasks/image-generation/flux-2/) — FLUX.2-dev (需要授权)
- [flux-2-klein](./model-tasks/image-generation/flux-2-klein/) — FLUX.2 Klein
- [hunyuan-image](./model-tasks/image-generation/hunyuan-image/) — Tencent Hunyuan-Image
- [ming-image-design](./model-tasks/image-generation/ming-image-design/) — Ming-Image 版面设计
- [ming-image-layer](./model-tasks/image-generation/ming-image-layer/) — Ming-Image 多图层分解
- [qwen-image](./model-tasks/image-generation/qwen-image/) — Qwen-Image 2.1
- [qwen-image-edit-2509](./model-tasks/image-generation/qwen-image-edit-2509/) — Qwen-Image-Edit 2509
- [qwen-image-pruna](./model-tasks/image-generation/qwen-image-pruna/) — Qwen-Image 2.1 + Pruna LoRA
- [sdxl](./model-tasks/image-generation/sdxl/) — Stable Diffusion XL

#### image-text-to-text
- [glm-ocr](./model-tasks/image-text-to-text/glm-ocr/) — GLM-OCR 文档 VLM
- [idefics3](./model-tasks/image-text-to-text/idefics3/) — HuggingFaceM4 Idefics3
- [internvl](./model-tasks/image-text-to-text/internvl/) — OpenGVLab InternVL
- [lighton-ocr](./model-tasks/image-text-to-text/lighton-ocr/) — LightOnOCR-2
- [llava](./model-tasks/image-text-to-text/llava/) — LLaVA 1.5
- [llava-next](./model-tasks/image-text-to-text/llava-next/) — LLaVA-NeXT
- [muse-glimmer](./model-tasks/image-text-to-text/muse-glimmer/) — Meta Muse-Glimmer
- [olm-ocr/vllm](./model-tasks/image-text-to-text/olm-ocr/vllm/) — 通过 vLLM 运行 olmOCR
- [qwen2-vl](./model-tasks/image-text-to-text/qwen2-vl/) — Qwen2-VL
- [qwen25-vl/huggingface](./model-tasks/image-text-to-text/qwen25-vl/huggingface/) — Qwen2.5-VL
- [qwen3-27b](./model-tasks/image-text-to-text/qwen3-27b/) — Qwen3.6-27B 多模态
- [reka-edge](./model-tasks/image-text-to-text/reka-edge/) — Reka Edge VLM
- [ui-tars](./model-tasks/image-text-to-text/ui-tars/) — ByteDance UI-TARS GUI 智能体

#### image-to-text
- [blip](./model-tasks/image-to-text/blip/) — BLIP 图像描述
- [blip2](./model-tasks/image-to-text/blip2/) — BLIP-2 Q-Former VQA
- [donut](./model-tasks/image-to-text/donut/) — Donut 文档 VQA
- [git](./model-tasks/image-to-text/git/) — Microsoft GIT 图像描述
- [kosmos2](./model-tasks/image-to-text/kosmos2/) — Kosmos-2 带定位的描述
- [pix2struct](./model-tasks/image-to-text/pix2struct/) — Pix2Struct 屏幕截图转文本
- [rapidocr](./model-tasks/image-to-text/rapidocr/) — RapidOCR ONNX

#### image-embedding
- [clip](./model-tasks/image-embedding/clip/) — CLIP 图像嵌入
- [dinov2](./model-tasks/image-embedding/dinov2/) — DINOv2 自监督
- [nemotron-embed-vl](./model-tasks/image-embedding/nemotron-embed-vl/) — NVIDIA Llama Nemotron VL
- [siglip](./model-tasks/image-embedding/siglip/) — SigLIP 图像嵌入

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
- [hed](./model-tasks/image-edge-detection/hed/) — HED 软边缘
- [lineart](./model-tasks/image-edge-detection/lineart/) — Lineart (realistic/coarse)
- [pidinet](./model-tasks/image-edge-detection/pidinet/) — PiDiNet 软边缘

#### image-deblurring
- [hi-diff](./model-tasks/image-deblurring/hi-diff/) — HI-Diff 扩散去模糊
- [misc-filter](./model-tasks/image-deblurring/misc-filter/) — 经典滤波去模糊

#### image-text-scoring
- [clip](./model-tasks/image-text-scoring/clip/) — CLIPScore 两两/排序
- [siglip](./model-tasks/image-text-scoring/siglip/) — SigLIP 两两/排序评分

#### image-to-3d
- [anigen](./model-tasks/image-to-3d/anigen/) — AniGen 绑定骨骼网格
- [hi3d](./model-tasks/image-to-3d/hi3d/) — Hi3D v1.0 精细化
- [pixal3d](./model-tasks/image-to-3d/pixal3d/) — Pixal3D 单张图像
- [pixal3d-mv](./model-tasks/image-to-3d/pixal3d-mv/) — Pixal3D 多视角
- [triposplat](./model-tasks/image-to-3d/triposplat/) — TripoSplat 高斯泼溅
- [world-mirror](./model-tasks/image-to-3d/world-mirror/) — HunyuanWorld-Mirror 2.0

#### depth-estimation
- [depth-anything](./model-tasks/depth-estimation/depth-anything/) — Depth Anything V2
- [dpt](./model-tasks/depth-estimation/dpt/) — Intel DPT

#### object-detection / object-tracking
- [object-detection/yolo](./model-tasks/object-detection/yolo/) — YOLO 物体检测
- [object-tracking/yolo](./model-tasks/object-tracking/yolo/) — YOLO + ByteTrack/BoT-SORT

#### face-detection
- [blazeface](./model-tasks/face-detection/blazeface/) — MediaPipe BlazeFace
- [insightface](./model-tasks/face-detection/insightface/) — InsightFace antelopev2
- [yolo](./model-tasks/face-detection/yolo/) — YOLO 人脸检测器

#### face-embedding
- [dlib](./model-tasks/face-embedding/dlib/) — dlib ResNet (仅模式)
- [facenet](./model-tasks/face-embedding/facenet/) — facenet-pytorch (仅模式)
- [insightface](./model-tasks/face-embedding/insightface/) — InsightFace antelopev2

#### face-swap / face-tracking / face-emotion
- [face-swap/insightface](./model-tasks/face-swap/insightface/) — 基于 InsightFace 的 InSwapper
- [face-tracking/insightface](./model-tasks/face-tracking/insightface/) — InsightFace 人脸跟踪
- [face-tracking/yolo](./model-tasks/face-tracking/yolo/) — YOLO 人脸跟踪
- [face-emotion-classification/hsemotion](./model-tasks/face-emotion-classification/hsemotion/) — HSEmotion

#### pose / hand
- [pose-detection/blazepose](./model-tasks/pose-detection/blazepose/) — MediaPipe BlazePose
- [pose-detection/yolo](./model-tasks/pose-detection/yolo/) — YOLO 姿态
- [pose-tracking/yolo](./model-tasks/pose-tracking/yolo/) — YOLOv8-pose + ByteTrack
- [hand-detection/blazehand](./model-tasks/hand-detection/blazehand/) — MediaPipe Hand Landmarker

#### active-speaker-detection / human-mesh-recovery
- [active-speaker-detection/light-asd](./model-tasks/active-speaker-detection/light-asd/) — Light-ASD
- [human-mesh-recovery/gvhmr](./model-tasks/human-mesh-recovery/gvhmr/) — GVHMR 时序 SMPL-X
- [human-mesh-recovery/hmr2](./model-tasks/human-mesh-recovery/hmr2/) — HMR2 单图像 SMPL

#### speech-to-text
- [crisper-whisper](./model-tasks/speech-to-text/crisper-whisper/) — CrisperWhisper 2.0 逐字转录
- [faster-whisper](./model-tasks/speech-to-text/faster-whisper/) — Faster-Whisper CT2
- [fun-asr](./model-tasks/speech-to-text/fun-asr/) — 带 VAD + 标点的 Fun-ASR
- [vibevoice](./model-tasks/speech-to-text/vibevoice/) — VibeVoice-ASR 长音频
- [vibevoice-streaming](./model-tasks/speech-to-text/vibevoice-streaming/) — VibeVoice-ASR 流式
- [voxtral](./model-tasks/speech-to-text/voxtral/) — Mistral Voxtral (需要授权)
- [whisper](./model-tasks/speech-to-text/whisper/) — Whisper large-v3-turbo

#### text-to-speech
- [chatterbox](./model-tasks/text-to-speech/chatterbox/) — ResembleAI Chatterbox TTS
- [cosyvoice-clone](./model-tasks/text-to-speech/cosyvoice-clone/) — CosyVoice2 零样本克隆
- [fireredtts3-clone](./model-tasks/text-to-speech/fireredtts3-clone/) — FireRedTTS3-Base 克隆
- [fireredtts3-design](./model-tasks/text-to-speech/fireredtts3-design/) — FireRedTTS3-Instruct 语音设计
- [fireredtts3-edit](./model-tasks/text-to-speech/fireredtts3-edit/) — FireRedTTS3-Instruct 语音编辑
- [kokoro](./model-tasks/text-to-speech/kokoro/) — Kokoro 82M
- [luxtts-clone](./model-tasks/text-to-speech/luxtts-clone/) — LuxTTS ZipVoice 克隆
- [qwen-tts-clone](./model-tasks/text-to-speech/qwen-tts-clone/) — Qwen3-TTS 语音克隆
- [qwen-tts-design](./model-tasks/text-to-speech/qwen-tts-design/) — Qwen3-TTS 语音设计
- [qwen-tts-generate](./model-tasks/text-to-speech/qwen-tts-generate/) — Qwen3-TTS 预设音色
- [supertonic](./model-tasks/text-to-speech/supertonic/) — Supertonic 3
- [tada-clone](./model-tasks/text-to-speech/tada-clone/) — HumeAI TADA 克隆

#### voice / speaker
- [voice-activity-detection/silero](./model-tasks/voice-activity-detection/silero/) — Silero VAD
- [voice-embedding/pyannote](./model-tasks/voice-embedding/pyannote/) — pyannote.audio 说话人嵌入
- [speaker-diarization/pyannote](./model-tasks/speaker-diarization/pyannote/) — pyannote diarization 3.1
- [speaker-diarization/nemotron](./model-tasks/speaker-diarization/nemotron/) — NVIDIA Nemotron 3 Diarization
- [audio-source-separation/sam-audio](./model-tasks/audio-source-separation/sam-audio/) — SAM-Audio 分割

#### music
- [music-generation/ace-step](./model-tasks/music-generation/ace-step/) — ACE-Step 1.5
- [music-generation/midi-ddsp](./model-tasks/music-generation/midi-ddsp/) — MIDI-DDSP 合成
- [music-generation/minimax-music3](./model-tasks/music-generation/minimax-music3/) — MiniMax-Music3
- [music-generation/yue2](./model-tasks/music-generation/yue2/) — YuE2 整曲生成
- [music-source-separation/demucs](./model-tasks/music-source-separation/demucs/) — Demucs v4
- [music-source-separation/mdx-net](./model-tasks/music-source-separation/mdx-net/) — UVR-MDX-Net
- [music-source-separation/mdx23c-drumsep](./model-tasks/music-source-separation/mdx23c-drumsep/) — MDX23C drumsep
- [music-source-separation/mel-band-roformer](./model-tasks/music-source-separation/mel-band-roformer/) — Mel-Band RoFormer 人声
- [music-transcription/basic-pitch](./model-tasks/music-transcription/basic-pitch/) — Spotify Basic Pitch
- [music-transcription/game](./model-tasks/music-transcription/game/) — openvpi GAME 人声转录
- [music-transcription/piano-transcription](./model-tasks/music-transcription/piano-transcription/) — 高分辨率钢琴转录
- [music-beat-tracking/beat-this](./model-tasks/music-beat-tracking/beat-this/) — Beat This!
- [music-embedding/sampleid](./model-tasks/music-embedding/sampleid/) — Sony Sample ID
- [music-pitch-estimation/pesto](./model-tasks/music-pitch-estimation/pesto/) — PESTO 自监督音高
- [music-performance/virtuoso-net](./model-tasks/music-performance/virtuoso-net/) — VirtuosoNet 表现力钢琴

#### video
- [video-embedding/videomae](./model-tasks/video-embedding/videomae/) — VideoMAE
- [video-embedding/xclip](./model-tasks/video-embedding/xclip/) — X-CLIP
- [video-text-scoring/xclip](./model-tasks/video-text-scoring/xclip/) — X-CLIP 视频-文本评分
- [video-to-video/animatediff](./model-tasks/video-to-video/animatediff/) — AnimateDiff (SD 1.5)
- [video-to-video/minimax-h3](./model-tasks/video-to-video/minimax-h3/) — MiniMax-H3 ref2va
- [video-to-video/wan-animate](./model-tasks/video-to-video/wan-animate/) — Wan-Animate 14B
- [image-to-video/minimax-h3](./model-tasks/image-to-video/minimax-h3/) — MiniMax-H3 I2V
- [image-to-video/minimax-h3-runpod](./model-tasks/image-to-video/minimax-h3-runpod/) — 在 RunPod 上运行 MiniMax-H3 I2V
- [image-to-video/pi-h3](./model-tasks/image-to-video/pi-h3/) — pi-H3 I2V
- [image-to-video/wan](./model-tasks/image-to-video/wan/) — Wan 2.2 I2V
- [text-to-video/minimax-h3](./model-tasks/text-to-video/minimax-h3/) — MiniMax-H3 T2V
- [text-to-video/minimax-h3-runpod](./model-tasks/text-to-video/minimax-h3-runpod/) — 在 RunPod 上运行 MiniMax-H3 T2V
- [text-to-video/minimax-h3-turbo](./model-tasks/text-to-video/minimax-h3-turbo/) — MiniMax-H3 T2V turbo
- [text-to-video/pi-h3](./model-tasks/text-to-video/pi-h3/) — pi-H3 T2V
- [text-to-video/wan](./model-tasks/text-to-video/wan/) — Wan 2.2 T2V
- [shot-boundary-detection/transnetv2](./model-tasks/shot-boundary-detection/transnetv2/) — TransNetV2 镜头边界

#### avatar / lip sync
- [lip-sync/latentsync](./model-tasks/lip-sync/latentsync/) — LatentSync
- [lip-sync/musetalk](./model-tasks/lip-sync/musetalk/) — MuseTalk
- [lip-sync/wav2lip](./model-tasks/lip-sync/wav2lip/) — Wav2Lip
- [talking-head/echomimic](./model-tasks/talking-head/echomimic/) — EchoMimic 人像/半身
- [talking-head/float](./model-tasks/talking-head/float/) — Float 情感条件
- [talking-head/hallo2](./model-tasks/talking-head/hallo2/) — Hallo2 高分辨率
- [talking-head/hallo3](./model-tasks/talking-head/hallo3/) — Hallo3 DiT (CogVideoX-5B)
- [talking-head/sadtalker](./model-tasks/talking-head/sadtalker/) — SadTalker
- [talking-head/sonic](./model-tasks/talking-head/sonic/) — Sonic
- [motion-generation/kimodo](./model-tasks/motion-generation/kimodo/) — Kimodo 动作生成

### Agents

使用 ReAct 循环和工具调用的自主智能体。

- [code-reviewer](./agents/code-reviewer/) — 自动代码审查智能体
- [design-md-generator](./agents/design-md-generator/) — 基于网站分析生成 DESIGN.md
- [disk-analyzer](./agents/disk-analyzer/) — 磁盘使用分析智能体
- [human-in-the-loop](./agents/human-in-the-loop/) — 对危险操作的审批门
- [kpop-fancam-collector](./agents/kpop-fancam-collector/) — K-pop 粉丝拍摄发现/收集智能体
- [multi-tool](./agents/multi-tool/) — 多工具智能体演示
- [rag-assistant](./agents/rag-assistant/) — 基于 RAG 的知识库问答
- [web-page-analyzer](./agents/web-page-analyzer/) — 网页内容分析
- [web-researcher](./agents/web-researcher/) — 自主网络研究智能体
- [web3-airdrop-hunter](./agents/web3-airdrop-hunter/) — Web3 空投发现智能体

### Showcase

组合多个组件的端到端管道。

- [analyze-disk-usage](./showcases/analyze-disk-usage/) — 收集磁盘使用数据 → GPT-4o 分析
- [make-inspiring-quote-voice](./showcases/make-inspiring-quote-voice/) — 生成名言 → 转换为语音
- [find-person-scenes](./showcases/find-person-scenes/) — 通过人脸嵌入定位视频中目标人物出现的场景
- [vibevoice-realtime-tts](./showcases/vibevoice-realtime-tts/) — 基于 Microsoft VibeVoice 的实时 WebSocket TTS
- [upscale-video](./showcases/upscale-video/) — 逐帧超分辨率放大视频（保留音轨）
- [echo-server](./showcases/echo-server/) — 最小 HTTP 回显服务器

### Media Processing

音频、视频、图像处理组件。

#### 音频
- [audio-extractor](./media-processing/audio-extractor/) — 从视频中提取音频
- [audio-feature-extractor](./media-processing/audio-feature-extractor/) — 提取频谱/波形特征
- [audio-analyzer](./media-processing/audio-analyzer/) — 检查响度、峰值、增益、静音、能量
- [audio-capture](./media-processing/audio-capture/) — 将麦克风或系统回环捕获为 AAC 流
- [audio-clipper](./media-processing/audio-clipper/) — 基于 ffmpeg 的无损时间段裁剪
- [audio-mixer](./media-processing/audio-mixer/) — 使用 ffmpeg 混合多个音频源
- [audio-normalizer](./media-processing/audio-normalizer/) — 带真实峰值上限的 LUFS 响度归一化
- [audio-processor](./media-processing/audio-processor/) — DSP 链（EQ、动态、空间、效果）
- [audio-silence-detector](./media-processing/audio-silence-detector/) — 使用 ffmpeg `silencedetect` 定位静音区
- [audio-spectrum-to-video](./media-processing/audio-spectrum-to-video/) — 将音频渲染为均衡器风格的 MP4
- [audio-synchronizer](./media-processing/audio-synchronizer/) — 计算多源录音之间的时间偏移
- [music-analyzer](./media-processing/music-analyzer/) — 提取节奏/调性/频谱属性
- [music-segment-detector](./media-processing/music-segment-detector/) — 查找前奏/主歌/副歌段落边界
- [speech-to-text-with-correction](./media-processing/speech-to-text-with-correction/) — 与参考稿对齐的 Whisper STT
- [speech-to-text-with-vad](./media-processing/speech-to-text-with-vad/) — Silero VAD 预分段 + Whisper STT
- [voice-silence-remover](./media-processing/voice-silence-remover/) — 通过 Silero VAD + 裁剪器从人声中去除静音/噪声

#### 视频
- [video-converter](./media-processing/video-converter/) — 视频格式/编解码器转换
- [video-scene-detector](./media-processing/video-scene-detector/) — 检测视频场景变化
- [video-scene-splitter](./media-processing/video-scene-splitter/) — 检测场景并按文件分割保存
- [video-capture](./media-processing/video-capture/) — 将本地摄像头捕获为分段 MP4 流
- [video-clipper](./media-processing/video-clipper/) — 基于 ffmpeg 的无损时间段裁剪
- [video-mixer](./media-processing/video-mixer/) — 使用 ffmpeg 合成多个视频
- [video-playback](./media-processing/video-playback/) — 通过 ffplay 在 OS 原生窗口播放视频
- [video-processor](./media-processing/video-processor/) — 逐帧缩放/裁剪/填充/翻转/旋转
- [video-silence-remover](./media-processing/video-silence-remover/) — 通过 Silero VAD + 裁剪器从视频中去除静音/噪声
- [video-dubbing](./media-processing/video-dubbing/) — 端到端配音 (Whisper → 翻译 → TTS → Wav2Lip)
- [video-to-gif](./media-processing/video-to-gif/) — 将视频（或片段）转换为 GIF 动图
- [screen-capture](./media-processing/screen-capture/) — 将屏幕/区域/麦克风捕获为连续流
- [youtube-downloader](./media-processing/youtube-downloader/) — 基于 Cookie 认证的 YouTube 下载
- [face-mosaic](./media-processing/face-mosaic/) — 视频内人脸像素化/模糊（流式，保留音轨）
- [pose-skeleton-overlay](./media-processing/pose-skeleton-overlay/) — 在每帧视频上叠加 YOLOv8-pose 骨骼
- [nsfw-mosaic](./media-processing/nsfw-mosaic/) — 视频内 NSFW 区域像素化/模糊（流式，保留音轨）

#### 图像
- [image-processor](./media-processing/image-processor/) — 缩放、裁剪、旋转、滤镜、调整
- [image-processor-dual-input](./media-processing/image-processor-dual-input/) — URL + 上传双输入图像处理
- [face-gender-annotate](./media-processing/face-gender-annotate/) — 按男/女着色绘制人脸边界框
- [nsfw-annotate](./media-processing/nsfw-annotate/) — 为 NSFW 检测结果绘制带标签的边界框
- [pose-brightness-sweep](./media-processing/pose-brightness-sweep/) — 跨亮度变体比较 YOLO-pose
- [html-animation-to-video](./media-processing/html-animation-to-video/) — 将 HTML 动画渲染为 MP4

#### 元数据 / 3D
- [media-inspector](./media-processing/media-inspector/) — 通过 ffprobe + exiftool 读取元数据
- [model-3d-converter](./media-processing/model-3d-converter/) — 在 3D 资产格式之间转换

### Media Broadcast

直播管道。

- [youtube-live](./media-broadcast/youtube-live/) — 基于共享数据队列的连续 YouTube Live RTMP 推流

### Web Automation

- [web-scraper](./web-automation/web-scraper/) — 基于 CSS/XPath 选择器的网页抓取
- [web-browser](./web-automation/web-browser/) — 无头浏览器自动化（支持 CAPTCHA 处理）
- [capture-youtube-video](./web-automation/capture-youtube-video/) — 通过浏览器录制 YouTube 播放

### Text Processing

- [split-text](./text-processing/split-text/) — 支持重叠配置的文本分块
- [load-document](./text-processing/load-document/) — 加载并分块 PDF/DOCX/HTML 文档 (Docling, pypdf)

### Data Streaming

流式输入/输出。

- [video-to-frames](./data-streaming/video-to-frames/) — 视频帧流式传输
- [video-to-frames-bulk](./data-streaming/video-to-frames-bulk/) — 目录内所有视频的帧流式传输
- [youtube-live-chat](./data-streaming/youtube-live-chat/) — YouTube 实时聊天消息流式传输
- [data-queue-basic](./data-streaming/data-queue-basic/) — 基于共享 `data-queue` 的生产者/消费者
- [data-queue-audio-playback](./data-streaming/data-queue-audio-playback/) — 跨工作流的队列音频播放
- [sentence-splitter](./data-streaming/sentence-splitter/) — 将 OpenAI 流通过句子分割器
- [llm-streaming-voice](./data-streaming/llm-streaming-voice/) — LLM → 句子分割 → TTS → 队列播放端到端

### Job Flow

工作流控制模式。

#### Conditional Routing
- [conditional-routing/if](./job-flow/conditional-routing/if/) — `if` 条件路由
- [conditional-routing/switch](./job-flow/conditional-routing/switch/) — `switch` 路由
- [conditional-routing/random](./job-flow/conditional-routing/random/) — 随机路由
- [canary-rollout](./job-flow/canary-rollout/) — 用于金丝雀发布的会话粘性随机路由

#### Job 生命周期
- [hook](./job-flow/hook/) — before/after Python hook
- [interrupt](./job-flow/interrupt/) — 人工审批门

### Workflow Queue

通过 Redis 队列进行分布式工作流执行。

- [non-stream](./workflow-queue/non-stream/) — 基础 dispatcher/subscriber 模式
- [stream](./workflow-queue/stream/) — 基于 Redis Streams 和 SSE 的流式输出

### MCP Servers

使用 model-compose 构建 MCP（Model Context Protocol）服务器。

- [korea-dart-mcp](./mcp-servers/korea-dart-mcp/) — 暴露 Korea DART 披露信息的 MCP 服务器
- [slack-bot](./mcp-servers/slack-bot/) — 支持 Slack 机器人的 MCP 服务器
- [audio-processor-mcp](./mcp-servers/audio-processor-mcp/) — 通过 stdio 暴露 DSP 音频效果的 MCP 服务器

### Integrations

外部基础设施集成。

#### Channels
- [channels/telegram](./integrations/channels/telegram/) — 基于 webhook 的 Telegram 机器人

#### Vector Stores
- [vector-store/chroma](./integrations/vector-store/chroma/) — ChromaDB
- [vector-store/milvus](./integrations/vector-store/milvus/) — Milvus

#### Graph Stores
- [graph-store/neo4j](./integrations/graph-store/neo4j/) — Neo4j
- [graph-store/arangodb](./integrations/graph-store/arangodb/) — ArangoDB

#### Key-Value Stores
- [key-value-store/redis](./integrations/key-value-store/redis/) — Redis
- [key-value-store/memory](./integrations/key-value-store/memory/) — 内存键值存储
- [key-value-store/sqlite](./integrations/key-value-store/sqlite/) — SQLite 键值存储

#### Search Engines
- [search-engine/sqlite](./integrations/search-engine/sqlite/) — SQLite FTS

#### Datasets
- [datasets/huggingface](./integrations/datasets/huggingface/) — HuggingFace datasets

#### Gateway（隧道）
- [gateway/http-tunnel/ngrok](./integrations/gateway/http-tunnel/ngrok/) — ngrok HTTP 隧道
- [gateway/http-tunnel/cloudflare](./integrations/gateway/http-tunnel/cloudflare/) — Cloudflare 隧道
- [gateway/http-tunnel/cloudflare-named](./integrations/gateway/http-tunnel/cloudflare-named/) — Cloudflare 命名隧道
- [gateway/ssh-tunnel](./integrations/gateway/ssh-tunnel/) — SSH 远程端口转发

### Runtime

组件执行运行时。

- [process](./runtime/process/) — 原生进程
- [embedded](./runtime/embedded/) — 嵌入控制器进程内运行
- [virtualenv-python](./runtime/virtualenv-python/) — Python virtualenv
- [virtualenv-pyenv](./runtime/virtualenv-pyenv/) — pyenv 管理的 virtualenv
- [docker-shell](./runtime/docker-shell/) — Docker 容器内的 shell 命令
- [docker-model](./runtime/docker-model/) — Docker 容器内的本地模型
- [docker-custom-image](./runtime/docker-custom-image/) — 自定义 Docker 镜像构建
- [docker-nginx](./runtime/docker-nginx/) — Nginx 容器提供静态文件服务
- [apple-container](./runtime/apple-container/) — Apple Container 运行时

---

## 🚀 下一步

1. 浏览与您用例匹配的分类
2. 复制示例作为项目起点
3. 根据需要修改 `model-compose.yml`
4. 详细文档请参考 [User Guide](../docs/user-guide/)

---

## 🤝 贡献示例

有实用的示例想要分享？

1. 在 `examples/` 下对应分类中创建新目录
2. 添加 `model-compose.yml` 文件
3. 参考相邻示例的样式编写 `README.md`、`README.ko.md` 和 `README.zh-cn.md`
4. 更新本索引
5. 提交 Pull Request

---

## 📚 更多资源

- [User Guide](../docs/user-guide/) — 综合文档
- [GitHub Repository](https://github.com/hanyeol/model-compose) — 源代码与 issues

---

## 📖 其他语言

- **🇬🇧 English**: [English User Guide](README.md)
- **🇰🇷 한국어**: [한국어 사용자 가이드](README.ko.md)

---

**Happy Composing! 🎉**
