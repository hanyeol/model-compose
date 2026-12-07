# Model-Compose 예제

이 디렉터리에는 model-compose의 기능과 사용 사례를 시연하는 실용 예제들이 담겨 있습니다. 각 예제는 바로 실행 가능한 `model-compose.yml` 설정 파일과 언어별 README를 포함합니다.

## 📋 빠른 시작

예제 실행:

```bash
cd examples/<category>/<example-name>
model-compose up
```

특정 워크플로만 실행:

```bash
cd examples/<category>/<example-name>
model-compose run <workflow-name> --input '{"key": "value"}'
```

---

## 📂 예제 구조

각 예제 디렉터리에는 일반적으로 다음이 포함됩니다:

```
example-name/
├── model-compose.yml       # 메인 설정 파일
├── README.md               # 영어 문서
├── README.ko.md            # 한국어 문서
├── README.zh-cn.md         # 중국어 간체 문서
└── .env.sample             # 환경 변수 템플릿 (선택)
```

---

## 🔑 환경 변수

많은 예제가 API 키를 필요로 합니다. 예제 디렉터리에 `.env` 파일을 만들어 주세요:

```bash
# OpenAI 예제
OPENAI_API_KEY=your-api-key

# Anthropic 예제
ANTHROPIC_API_KEY=your-api-key

# xAI 예제
XAI_API_KEY=your-api-key

# ElevenLabs 예제
ELEVENLABS_API_KEY=your-api-key

# HuggingFace 예제
HUGGINGFACE_TOKEN=your-token-here
```

---

## 🗂️ 카테고리

예제는 다음과 같이 최상위 카테고리로 정리되어 있습니다:

| 카테고리 | 다루는 내용 |
|---|---|
| [`model-providers/`](./model-providers/) | 외부 모델 API (OpenAI, Anthropic, xAI, Google, ElevenLabs, vLLM) |
| [`model-tasks/`](./model-tasks/) | 로컬 모델 태스크 (chat, embedding, TTS, vision 등) — HuggingFace / llama.cpp / vLLM |
| [`model-pipelines/`](./model-pipelines/) | 멀티 태스크 모델 파이프라인 (예: TTS → STT 왕복) |
| [`agents/`](./agents/) | ReAct 루프와 도구 사용을 활용한 자율 에이전트 |
| [`showcases/`](./showcases/) | 여러 컴포넌트를 조합한 end-to-end 파이프라인 |
| [`media-processing/`](./media-processing/) | 오디오, 비디오, 이미지 처리 컴포넌트 |
| [`media-broadcast/`](./media-broadcast/) | 라이브 방송 파이프라인 (RTMP, YouTube Live) |
| [`web-automation/`](./web-automation/) | 웹 스크래핑과 브라우저 자동화 |
| [`text-processing/`](./text-processing/) | 텍스트 분할과 전처리 |
| [`data-streaming/`](./data-streaming/) | 스트리밍 입출력 (프레임, 라이브 채팅) |
| [`job-flow/`](./job-flow/) | 워크플로 제어: 조건 분기, hook, interrupt |
| [`workflow-queue/`](./workflow-queue/) | 큐 기반 분산 워크플로 실행 |
| [`mcp-servers/`](./mcp-servers/) | MCP (Model Context Protocol) 서버 구축 |
| [`integrations/`](./integrations/) | 외부 인프라 (channels, stores, search, datasets, gateway) |
| [`runtime/`](./runtime/) | 컴포넌트 실행 런타임 (Docker, Apple Container, virtualenv 등) |

---

## 🎯 카테고리별 예제

### Model Providers

HTTP 클라이언트를 통해 접근하는 외부 모델 API.

#### OpenAI
- [openai-chat-completions](./model-providers/openai/openai-chat-completions/) — GPT 모델과 채팅
- [openai-chat-completions-stream](./model-providers/openai/openai-chat-completions-stream/) — 스트리밍 채팅
- [openai-audio-speech](./model-providers/openai/openai-audio-speech/) — OpenAI TTS로 음성 합성
- [openai-audio-transciptions](./model-providers/openai/openai-audio-transciptions/) — Whisper 음성 인식
- [openai-image-generations](./model-providers/openai/openai-image-generations/) — DALL-E 이미지 생성
- [openai-image-generations-multi](./model-providers/openai/openai-image-generations-multi/) — 다중 이미지 생성
- [openai-image-edits](./model-providers/openai/openai-image-edits/) — DALL-E 이미지 편집
- [openai-image-variations](./model-providers/openai/openai-image-variations/) — 이미지 변형 생성

#### Anthropic
- [anthropic-chat-completions](./model-providers/anthropic/anthropic-chat-completions/) — Claude 모델과 채팅
- [anthropic-chat-completions-stream](./model-providers/anthropic/anthropic-chat-completions-stream/) — Claude 스트리밍 채팅

#### xAI
- [xai-chat-completion](./model-providers/xai/xai-chat-completion/) — Grok 모델과 채팅

#### Google Cloud
- [google-cloud-vision](./model-providers/google/google-cloud-vision/) — Google Cloud Vision API로 이미지 분석

#### ElevenLabs
- [elevenlabs-text-to-speech](./model-providers/elevenlabs/elevenlabs-text-to-speech/) — 고품질 TTS

#### vLLM
- [vllm-chat-completion-stream](./model-providers/vllm/vllm-chat-completion-stream/) — vLLM 서버를 통한 스트리밍 채팅
- [vllm-text-to-speech](./model-providers/vllm/vllm-text-to-speech/) — vLLM-Omni + Qwen3-TTS 음성 합성

### 로컬 모델 태스크

HuggingFace, llama.cpp, vLLM, SGLang 또는 커스텀 드라이버를 통한 로컬 모델 실행. 각 예제는 `model-tasks/<task>/<family>[/<driver>]/` 경로에 위치합니다. 체크포인트, 하드웨어, 라이선스를 포함한 전체 아키텍처/패밀리 매트릭스는 [docs/supported-models.md](../docs/supported-models.md)를 참고하세요.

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
- [llama4/huggingface](./model-tasks/chat-completion/llama4/huggingface/) — Meta Llama 4 Scout (게이트)
- [longcat/huggingface](./model-tasks/chat-completion/longcat/huggingface/) — Meituan LongCat 2.0
- [mimo/vllm](./model-tasks/chat-completion/mimo/vllm/) — Xiaomi MiMo V2.6
- [minimax-m3/vllm](./model-tasks/chat-completion/minimax-m3/vllm/) — MiniMax M3
- [mistral-large/vllm](./model-tasks/chat-completion/mistral-large/vllm/) — Mistral Large 4
- [muse-spark/vllm](./model-tasks/chat-completion/muse-spark/vllm/) — Meta Muse Spark Open
- [nemotron3/huggingface](./model-tasks/chat-completion/nemotron3/huggingface/) — NVIDIA Nemotron 3 Super FP8
- [nex/huggingface](./model-tasks/chat-completion/nex/huggingface/) — Nex AGI Nex-N2.5 mini
- [phi4/huggingface](./model-tasks/chat-completion/phi4/huggingface/) — Microsoft Phi 4
- [qwen25/sglang](./model-tasks/chat-completion/qwen25/sglang/) — SGLang 기반 Qwen2.5
- [qwen25/sglang-stream](./model-tasks/chat-completion/qwen25/sglang-stream/) — Qwen2.5 스트리밍 (SGLang)
- [qwen25/vllm](./model-tasks/chat-completion/qwen25/vllm/) — vLLM 기반 Qwen2.5
- [qwen25/vllm-stream](./model-tasks/chat-completion/qwen25/vllm-stream/) — Qwen2.5 스트리밍 (vLLM)
- [qwen36-fp8/vllm-stream-vastai](./model-tasks/chat-completion/qwen36-fp8/vllm-stream-vastai/) — Vast.ai 상의 Qwen3.6 FP8
- [qwen36/huggingface-stream-vastai](./model-tasks/chat-completion/qwen36/huggingface-stream-vastai/) — Vast.ai 상의 Qwen3.6 HF
- [reka-flash/huggingface](./model-tasks/chat-completion/reka-flash/huggingface/) — Reka Flash 3
- [smollm3/huggingface](./model-tasks/chat-completion/smollm3/huggingface/) — SmolLM3 채팅
- [step/vllm](./model-tasks/chat-completion/step/vllm/) — StepFun Step 3.7 Flash
- [ternary-bonsai-quantized/llamacpp](./model-tasks/chat-completion/ternary-bonsai-quantized/llamacpp/) — Ternary Bonsai 2 (Q2_0 GGUF)
- [xing/huggingface](./model-tasks/chat-completion/xing/huggingface/) — XingChen Xing4.0

#### text-generation
- [llama-lora/huggingface](./model-tasks/text-generation/llama-lora/huggingface/) — LoRA 어댑터 기반 텍스트 생성
- [qwen2-quantized/llamacpp](./model-tasks/text-generation/qwen2-quantized/llamacpp/) — Qwen2 GGUF (llama.cpp)
- [qwen3/huggingface](./model-tasks/text-generation/qwen3/huggingface/) — HuggingFace 기반 Qwen3
- [qwen3/sglang](./model-tasks/text-generation/qwen3/sglang/) — SGLang 기반 Qwen3
- [qwen3/vllm](./model-tasks/text-generation/qwen3/vllm/) — vLLM 기반 Qwen3
- [smollm3/huggingface](./model-tasks/text-generation/smollm3/huggingface/) — HuggingFace 기반 SmolLM3
- [smollm3/sglang](./model-tasks/text-generation/smollm3/sglang/) — SGLang 기반 SmolLM3
- [smollm3/vllm](./model-tasks/text-generation/smollm3/vllm/) — vLLM 기반 SmolLM3

#### text-to-text
- [bart](./model-tasks/text-to-text/bart/) — 텍스트 요약 (BART)
- [bart-stream](./model-tasks/text-to-text/bart-stream/) — 스트리밍 텍스트 요약 (BART)
- [m2m100](./model-tasks/text-to-text/m2m100/) — 텍스트 번역 (M2M100)
- [m2m100-stream](./model-tasks/text-to-text/m2m100-stream/) — 스트리밍 텍스트 번역 (M2M100)
- [marian](./model-tasks/text-to-text/marian/) — 텍스트 번역 (Marian)
- [mbart](./model-tasks/text-to-text/mbart/) — 텍스트 번역 (mBART-50)
- [pegasus](./model-tasks/text-to-text/pegasus/) — 텍스트 요약 (PEGASUS)
- [t5](./model-tasks/text-to-text/t5/) — 지시 기반 텍스트-투-텍스트 (FLAN-T5)

#### text-embedding
- [arctic](./model-tasks/text-embedding/arctic/) — Snowflake Arctic Embed
- [bge](./model-tasks/text-embedding/bge/) — BAAI BGE
- [clip](./model-tasks/text-embedding/clip/) — CLIP (텍스트 쪽)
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
- [siglip](./model-tasks/text-embedding/siglip/) — SigLIP (텍스트 쪽)
- [stella](./model-tasks/text-embedding/stella/) — NovaSearch Stella

#### text-classification
- [toxic-comment](./model-tasks/text-classification/toxic-comment/) — 유해 댓글 분류기
- [zero-shot-nli](./model-tasks/text-classification/zero-shot-nli/) — 제로샷 NLI 분류

#### text-reranking
- [bge-reranker](./model-tasks/text-reranking/bge-reranker/) — BGE reranker v2-m3
- [cross-encoder-marco](./model-tasks/text-reranking/cross-encoder-marco/) — MS MARCO 크로스-인코더
- [gte-reranker](./model-tasks/text-reranking/gte-reranker/) — Alibaba GTE reranker
- [jina-reranker](./model-tasks/text-reranking/jina-reranker/) — Jina reranker v2
- [qwen3-reranker](./model-tasks/text-reranking/qwen3-reranker/) — Qwen3 reranker

#### typed-decision
- [clef](./model-tasks/typed-decision/clef/) — Cloudflare Clef
- [kev](./model-tasks/typed-decision/kev/) — Jared Palmer Kev-4B
- [laya](./model-tasks/typed-decision/laya/) — Convai Laya
- [nimble](./model-tasks/typed-decision/nimble/) — Bespoke Nimble-9B

#### audio-text-alignment
- [wav2vec2](./model-tasks/audio-text-alignment/wav2vec2/) — Wav2Vec2 CTC 강제 정렬

#### image-generation
- [flux](./model-tasks/image-generation/flux/) — FLUX.1-dev
- [flux-2](./model-tasks/image-generation/flux-2/) — FLUX.2-dev (게이트)
- [flux-2-klein](./model-tasks/image-generation/flux-2-klein/) — FLUX.2 Klein
- [hunyuan-image](./model-tasks/image-generation/hunyuan-image/) — Tencent Hunyuan-Image
- [ming-image-design](./model-tasks/image-generation/ming-image-design/) — Ming-Image 레이아웃 디자인
- [ming-image-layer](./model-tasks/image-generation/ming-image-layer/) — Ming-Image 멀티-레이어 분해
- [qwen-image](./model-tasks/image-generation/qwen-image/) — Qwen-Image 2.1
- [qwen-image-edit-2509](./model-tasks/image-generation/qwen-image-edit-2509/) — Qwen-Image-Edit 2509
- [qwen-image-pruna](./model-tasks/image-generation/qwen-image-pruna/) — Qwen-Image 2.1 + Pruna LoRA
- [sdxl](./model-tasks/image-generation/sdxl/) — Stable Diffusion XL

#### image-text-to-text
- [glm-ocr](./model-tasks/image-text-to-text/glm-ocr/) — GLM-OCR 문서 VLM
- [idefics3](./model-tasks/image-text-to-text/idefics3/) — HuggingFaceM4 Idefics3
- [internvl](./model-tasks/image-text-to-text/internvl/) — OpenGVLab InternVL
- [lighton-ocr](./model-tasks/image-text-to-text/lighton-ocr/) — LightOnOCR-2
- [llava](./model-tasks/image-text-to-text/llava/) — LLaVA 1.5
- [llava-next](./model-tasks/image-text-to-text/llava-next/) — LLaVA-NeXT
- [muse-glimmer](./model-tasks/image-text-to-text/muse-glimmer/) — Meta Muse-Glimmer
- [olm-ocr/vllm](./model-tasks/image-text-to-text/olm-ocr/vllm/) — vLLM 기반 olmOCR
- [qwen2-vl](./model-tasks/image-text-to-text/qwen2-vl/) — Qwen2-VL
- [qwen25-vl/huggingface](./model-tasks/image-text-to-text/qwen25-vl/huggingface/) — Qwen2.5-VL
- [qwen3-27b](./model-tasks/image-text-to-text/qwen3-27b/) — Qwen3.6-27B 멀티모달
- [reka-edge](./model-tasks/image-text-to-text/reka-edge/) — Reka Edge VLM
- [ui-tars](./model-tasks/image-text-to-text/ui-tars/) — ByteDance UI-TARS GUI 에이전트

#### image-to-text
- [blip](./model-tasks/image-to-text/blip/) — BLIP 캡셔닝
- [blip2](./model-tasks/image-to-text/blip2/) — BLIP-2 Q-Former VQA
- [donut](./model-tasks/image-to-text/donut/) — Donut 문서 VQA
- [git](./model-tasks/image-to-text/git/) — Microsoft GIT 캡셔닝
- [kosmos2](./model-tasks/image-to-text/kosmos2/) — Kosmos-2 그라운디드 디스크립션
- [pix2struct](./model-tasks/image-to-text/pix2struct/) — Pix2Struct 스크린샷-투-텍스트
- [rapidocr](./model-tasks/image-to-text/rapidocr/) — RapidOCR ONNX

#### image-embedding
- [clip](./model-tasks/image-embedding/clip/) — CLIP 이미지 임베딩
- [dinov2](./model-tasks/image-embedding/dinov2/) — DINOv2 자기지도 학습
- [nemotron-embed-vl](./model-tasks/image-embedding/nemotron-embed-vl/) — NVIDIA Llama Nemotron VL
- [siglip](./model-tasks/image-embedding/siglip/) — SigLIP 이미지 임베딩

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
- [hed](./model-tasks/image-edge-detection/hed/) — HED 소프트-엣지
- [lineart](./model-tasks/image-edge-detection/lineart/) — Lineart (realistic/coarse)
- [pidinet](./model-tasks/image-edge-detection/pidinet/) — PiDiNet 소프트-엣지

#### image-deblurring
- [hi-diff](./model-tasks/image-deblurring/hi-diff/) — HI-Diff 디퓨전 디블러링
- [misc-filter](./model-tasks/image-deblurring/misc-filter/) — 고전 필터 디블러링

#### image-text-scoring
- [clip](./model-tasks/image-text-scoring/clip/) — CLIPScore 페어와이즈/랭킹
- [siglip](./model-tasks/image-text-scoring/siglip/) — SigLIP 페어와이즈/랭킹 스코어링

#### image-to-3d
- [anigen](./model-tasks/image-to-3d/anigen/) — AniGen 리깅 메시
- [hi3d](./model-tasks/image-to-3d/hi3d/) — Hi3D v1.0 리파인먼트
- [pixal3d](./model-tasks/image-to-3d/pixal3d/) — Pixal3D 단일 이미지
- [pixal3d-mv](./model-tasks/image-to-3d/pixal3d-mv/) — Pixal3D 멀티뷰
- [triposplat](./model-tasks/image-to-3d/triposplat/) — TripoSplat 가우시안 스플랫
- [world-mirror](./model-tasks/image-to-3d/world-mirror/) — HunyuanWorld-Mirror 2.0

#### depth-estimation
- [depth-anything](./model-tasks/depth-estimation/depth-anything/) — Depth Anything V2
- [dpt](./model-tasks/depth-estimation/dpt/) — Intel DPT

#### object-detection / object-tracking
- [object-detection/yolo](./model-tasks/object-detection/yolo/) — YOLO 객체 감지
- [object-tracking/yolo](./model-tasks/object-tracking/yolo/) — YOLO + ByteTrack/BoT-SORT

#### face-detection
- [blazeface](./model-tasks/face-detection/blazeface/) — MediaPipe BlazeFace
- [insightface](./model-tasks/face-detection/insightface/) — InsightFace antelopev2
- [yolo](./model-tasks/face-detection/yolo/) — YOLO 얼굴 감지기

#### face-embedding
- [dlib](./model-tasks/face-embedding/dlib/) — dlib ResNet (스키마 전용)
- [facenet](./model-tasks/face-embedding/facenet/) — facenet-pytorch (스키마 전용)
- [insightface](./model-tasks/face-embedding/insightface/) — InsightFace antelopev2

#### face-swap / face-tracking / face-emotion
- [face-swap/insightface](./model-tasks/face-swap/insightface/) — InsightFace 기반 InSwapper
- [face-tracking/insightface](./model-tasks/face-tracking/insightface/) — InsightFace 얼굴 추적
- [face-tracking/yolo](./model-tasks/face-tracking/yolo/) — YOLO 얼굴 추적
- [face-emotion-classification/hsemotion](./model-tasks/face-emotion-classification/hsemotion/) — HSEmotion

#### pose / hand
- [pose-detection/blazepose](./model-tasks/pose-detection/blazepose/) — MediaPipe BlazePose
- [pose-detection/yolo](./model-tasks/pose-detection/yolo/) — YOLO 포즈
- [pose-tracking/yolo](./model-tasks/pose-tracking/yolo/) — YOLOv8-pose + ByteTrack
- [hand-detection/blazehand](./model-tasks/hand-detection/blazehand/) — MediaPipe Hand Landmarker

#### active-speaker-detection / human-mesh-recovery
- [active-speaker-detection/light-asd](./model-tasks/active-speaker-detection/light-asd/) — Light-ASD
- [human-mesh-recovery/gvhmr](./model-tasks/human-mesh-recovery/gvhmr/) — GVHMR 시간적 SMPL-X
- [human-mesh-recovery/hmr2](./model-tasks/human-mesh-recovery/hmr2/) — HMR2 단일 이미지 SMPL

#### speech-to-text
- [crisper-whisper](./model-tasks/speech-to-text/crisper-whisper/) — CrisperWhisper 2.0 축어식
- [faster-whisper](./model-tasks/speech-to-text/faster-whisper/) — Faster-Whisper CT2
- [fun-asr](./model-tasks/speech-to-text/fun-asr/) — VAD + 구두점 처리를 포함한 Fun-ASR
- [vibevoice](./model-tasks/speech-to-text/vibevoice/) — VibeVoice-ASR 장시간 전사
- [vibevoice-streaming](./model-tasks/speech-to-text/vibevoice-streaming/) — VibeVoice-ASR 스트리밍
- [voxtral](./model-tasks/speech-to-text/voxtral/) — Mistral Voxtral (게이트)
- [whisper](./model-tasks/speech-to-text/whisper/) — Whisper large-v3-turbo

#### text-to-speech
- [chatterbox](./model-tasks/text-to-speech/chatterbox/) — ResembleAI Chatterbox TTS
- [cosyvoice-clone](./model-tasks/text-to-speech/cosyvoice-clone/) — CosyVoice2 제로샷 클로닝
- [fireredtts3-clone](./model-tasks/text-to-speech/fireredtts3-clone/) — FireRedTTS3-Base 클로닝
- [fireredtts3-design](./model-tasks/text-to-speech/fireredtts3-design/) — FireRedTTS3-Instruct 음성 디자인
- [fireredtts3-edit](./model-tasks/text-to-speech/fireredtts3-edit/) — FireRedTTS3-Instruct 음성 편집
- [kokoro](./model-tasks/text-to-speech/kokoro/) — Kokoro 82M
- [luxtts-clone](./model-tasks/text-to-speech/luxtts-clone/) — LuxTTS ZipVoice 클로닝
- [qwen-tts-clone](./model-tasks/text-to-speech/qwen-tts-clone/) — Qwen3-TTS 음성 클로닝
- [qwen-tts-design](./model-tasks/text-to-speech/qwen-tts-design/) — Qwen3-TTS 음성 디자인
- [qwen-tts-generate](./model-tasks/text-to-speech/qwen-tts-generate/) — Qwen3-TTS 프리셋 음성
- [supertonic](./model-tasks/text-to-speech/supertonic/) — Supertonic 3
- [tada-clone](./model-tasks/text-to-speech/tada-clone/) — HumeAI TADA 클로닝

#### voice / speaker
- [voice-activity-detection/silero](./model-tasks/voice-activity-detection/silero/) — Silero VAD
- [voice-embedding/pyannote](./model-tasks/voice-embedding/pyannote/) — pyannote.audio 화자 임베딩
- [speaker-diarization/pyannote](./model-tasks/speaker-diarization/pyannote/) — pyannote diarization 3.1
- [speaker-diarization/nemotron](./model-tasks/speaker-diarization/nemotron/) — NVIDIA Nemotron 3 Diarization
- [audio-source-separation/sam-audio](./model-tasks/audio-source-separation/sam-audio/) — SAM-Audio 세그멘테이션

#### music
- [music-generation/ace-step](./model-tasks/music-generation/ace-step/) — ACE-Step 1.5
- [music-generation/midi-ddsp](./model-tasks/music-generation/midi-ddsp/) — MIDI-DDSP 합성
- [music-generation/minimax-music3](./model-tasks/music-generation/minimax-music3/) — MiniMax-Music3
- [music-generation/yue2](./model-tasks/music-generation/yue2/) — YuE2 전곡 생성
- [music-source-separation/demucs](./model-tasks/music-source-separation/demucs/) — Demucs v4
- [music-source-separation/mdx-net](./model-tasks/music-source-separation/mdx-net/) — UVR-MDX-Net
- [music-source-separation/mdx23c-drumsep](./model-tasks/music-source-separation/mdx23c-drumsep/) — MDX23C drumsep
- [music-source-separation/mel-band-roformer](./model-tasks/music-source-separation/mel-band-roformer/) — Mel-Band RoFormer 보컬
- [music-transcription/basic-pitch](./model-tasks/music-transcription/basic-pitch/) — Spotify Basic Pitch
- [music-transcription/game](./model-tasks/music-transcription/game/) — openvpi GAME 보컬 전사
- [music-transcription/piano-transcription](./model-tasks/music-transcription/piano-transcription/) — 고해상도 피아노 전사
- [music-beat-tracking/beat-this](./model-tasks/music-beat-tracking/beat-this/) — Beat This!
- [music-embedding/sampleid](./model-tasks/music-embedding/sampleid/) — Sony Sample ID
- [music-pitch-estimation/pesto](./model-tasks/music-pitch-estimation/pesto/) — PESTO 자기지도 피치 추정
- [music-performance/virtuoso-net](./model-tasks/music-performance/virtuoso-net/) — VirtuosoNet 표현력 있는 피아노

#### video
- [video-embedding/videomae](./model-tasks/video-embedding/videomae/) — VideoMAE
- [video-embedding/xclip](./model-tasks/video-embedding/xclip/) — X-CLIP
- [video-text-scoring/xclip](./model-tasks/video-text-scoring/xclip/) — X-CLIP 비디오-텍스트 스코어링
- [video-to-video/animatediff](./model-tasks/video-to-video/animatediff/) — AnimateDiff (SD 1.5)
- [video-to-video/minimax-h3](./model-tasks/video-to-video/minimax-h3/) — MiniMax-H3 ref2va
- [video-to-video/wan-animate](./model-tasks/video-to-video/wan-animate/) — Wan-Animate 14B
- [image-to-video/minimax-h3](./model-tasks/image-to-video/minimax-h3/) — MiniMax-H3 I2V
- [image-to-video/minimax-h3-runpod](./model-tasks/image-to-video/minimax-h3-runpod/) — RunPod 상의 MiniMax-H3 I2V
- [image-to-video/pi-h3](./model-tasks/image-to-video/pi-h3/) — pi-H3 I2V
- [image-to-video/wan](./model-tasks/image-to-video/wan/) — Wan 2.2 I2V
- [text-to-video/minimax-h3](./model-tasks/text-to-video/minimax-h3/) — MiniMax-H3 T2V
- [text-to-video/minimax-h3-runpod](./model-tasks/text-to-video/minimax-h3-runpod/) — RunPod 상의 MiniMax-H3 T2V
- [text-to-video/minimax-h3-turbo](./model-tasks/text-to-video/minimax-h3-turbo/) — MiniMax-H3 T2V turbo
- [text-to-video/pi-h3](./model-tasks/text-to-video/pi-h3/) — pi-H3 T2V
- [text-to-video/wan](./model-tasks/text-to-video/wan/) — Wan 2.2 T2V
- [shot-boundary-detection/transnetv2](./model-tasks/shot-boundary-detection/transnetv2/) — TransNetV2 샷 경계

#### avatar / lip sync
- [lip-sync/latentsync](./model-tasks/lip-sync/latentsync/) — LatentSync
- [lip-sync/musetalk](./model-tasks/lip-sync/musetalk/) — MuseTalk
- [lip-sync/wav2lip](./model-tasks/lip-sync/wav2lip/) — Wav2Lip
- [talking-head/echomimic](./model-tasks/talking-head/echomimic/) — EchoMimic 포트레이트/반신
- [talking-head/float](./model-tasks/talking-head/float/) — Float 감정 조건
- [talking-head/hallo2](./model-tasks/talking-head/hallo2/) — Hallo2 고해상도
- [talking-head/hallo3](./model-tasks/talking-head/hallo3/) — Hallo3 DiT (CogVideoX-5B)
- [talking-head/sadtalker](./model-tasks/talking-head/sadtalker/) — SadTalker
- [talking-head/sonic](./model-tasks/talking-head/sonic/) — Sonic
- [motion-generation/kimodo](./model-tasks/motion-generation/kimodo/) — Kimodo 모션 생성

### Agents

ReAct 루프와 도구 사용을 활용한 자율 에이전트.

- [code-reviewer](./agents/code-reviewer/) — 자동 코드 리뷰 에이전트
- [design-md-generator](./agents/design-md-generator/) — 웹사이트 분석 기반 DESIGN.md 생성
- [disk-analyzer](./agents/disk-analyzer/) — 디스크 사용량 분석 에이전트
- [human-in-the-loop](./agents/human-in-the-loop/) — 위험한 작업에 대한 승인 게이트
- [kpop-fancam-collector](./agents/kpop-fancam-collector/) — K-pop 팬캠 탐색/수집 에이전트
- [multi-tool](./agents/multi-tool/) — 다중 도구 에이전트 시연
- [rag-assistant](./agents/rag-assistant/) — RAG 기반 지식 Q&A
- [web-page-analyzer](./agents/web-page-analyzer/) — 웹 페이지 콘텐츠 분석
- [web-researcher](./agents/web-researcher/) — 자율 웹 리서치 에이전트
- [web3-airdrop-hunter](./agents/web3-airdrop-hunter/) — Web3 에어드랍 탐색 에이전트

### Showcase

여러 컴포넌트를 조합한 end-to-end 파이프라인.

- [analyze-disk-usage](./showcases/analyze-disk-usage/) — 디스크 사용량 수집 → GPT-4o 분석
- [make-inspiring-quote-voice](./showcases/make-inspiring-quote-voice/) — 명언 생성 → 음성 변환
- [find-person-scenes](./showcases/find-person-scenes/) — 얼굴 임베딩으로 비디오 내 인물 등장 장면 검색
- [vibevoice-realtime-tts](./showcases/vibevoice-realtime-tts/) — Microsoft VibeVoice 기반 실시간 WebSocket TTS
- [upscale-video](./showcases/upscale-video/) — 비디오를 프레임 단위 슈퍼레졸루션으로 업스케일 (오디오 보존)
- [echo-server](./showcases/echo-server/) — 최소 HTTP 에코 서버

### Media Processing

오디오, 비디오, 이미지 처리 컴포넌트.

#### 오디오
- [audio-extractor](./media-processing/audio-extractor/) — 비디오에서 오디오 추출
- [audio-feature-extractor](./media-processing/audio-feature-extractor/) — 스펙트럼/파형 특성 추출
- [audio-analyzer](./media-processing/audio-analyzer/) — 라우드니스, 피크, 게인, 무음, 에너지 분석
- [audio-capture](./media-processing/audio-capture/) — 마이크/시스템 루프백을 AAC 스트림으로 캡처
- [audio-clipper](./media-processing/audio-clipper/) — ffmpeg 기반 무손실 구간 자르기
- [audio-mixer](./media-processing/audio-mixer/) — ffmpeg로 여러 오디오 소스 믹싱
- [audio-normalizer](./media-processing/audio-normalizer/) — 트루피크 상한 적용 LUFS 라우드니스 정규화
- [audio-processor](./media-processing/audio-processor/) — DSP 체인 (EQ, 다이내믹, 공간, 이펙트)
- [audio-silence-detector](./media-processing/audio-silence-detector/) — ffmpeg `silencedetect`로 무음 구간 검출
- [audio-spectrum-to-video](./media-processing/audio-spectrum-to-video/) — 오디오를 이퀄라이저 스타일 MP4로 렌더링
- [audio-synchronizer](./media-processing/audio-synchronizer/) — 멀티소스 녹음 간 시간 오프셋 계산
- [music-analyzer](./media-processing/music-analyzer/) — 리듬/조성/스펙트럼 속성 추출
- [music-segment-detector](./media-processing/music-segment-detector/) — 인트로/버스/코러스 구간 경계 검출
- [speech-to-text-with-correction](./media-processing/speech-to-text-with-correction/) — 참조 스크립트에 정렬한 Whisper STT
- [speech-to-text-with-vad](./media-processing/speech-to-text-with-vad/) — Silero VAD 프리세그멘테이션 + Whisper STT
- [voice-silence-remover](./media-processing/voice-silence-remover/) — Silero VAD + 클리퍼로 음성에서 무음/노이즈 제거

#### 비디오
- [video-converter](./media-processing/video-converter/) — 비디오 포맷/코덱 변환
- [video-scene-detector](./media-processing/video-scene-detector/) — 비디오 장면 변화 감지
- [video-scene-splitter](./media-processing/video-scene-splitter/) — 씬을 감지해 파일별로 분할 저장
- [video-capture](./media-processing/video-capture/) — 로컬 카메라를 프래그먼트 MP4 스트림으로 캡처
- [video-clipper](./media-processing/video-clipper/) — ffmpeg 기반 무손실 구간 자르기
- [video-mixer](./media-processing/video-mixer/) — ffmpeg로 여러 비디오 컴포지트
- [video-playback](./media-processing/video-playback/) — ffplay로 OS 네이티브 창에서 비디오 재생
- [video-processor](./media-processing/video-processor/) — 프레임 단위 리사이즈/크롭/패딩/플립/회전
- [video-silence-remover](./media-processing/video-silence-remover/) — Silero VAD + 클리퍼로 비디오에서 무음/노이즈 제거
- [video-dubbing](./media-processing/video-dubbing/) — 엔드투엔드 더빙 (Whisper → 번역 → TTS → Wav2Lip)
- [video-to-gif](./media-processing/video-to-gif/) — 비디오(또는 클립)를 애니메이션 GIF로 변환
- [screen-capture](./media-processing/screen-capture/) — 화면/영역/마이크를 연속 스트림으로 캡처
- [youtube-downloader](./media-processing/youtube-downloader/) — 쿠키 인증 기반 YouTube 다운로드
- [face-mosaic](./media-processing/face-mosaic/) — 비디오 내 얼굴 픽셀화/블러 (스트리밍, 오디오 보존)
- [pose-skeleton-overlay](./media-processing/pose-skeleton-overlay/) — 모든 프레임에 YOLOv8-pose 스켈레톤 오버레이
- [nsfw-mosaic](./media-processing/nsfw-mosaic/) — 비디오 내 NSFW 영역 픽셀화/블러 (스트리밍, 오디오 보존)

#### 이미지
- [image-processor](./media-processing/image-processor/) — 리사이즈, 크롭, 회전, 필터, 조정
- [image-processor-dual-input](./media-processing/image-processor-dual-input/) — URL + 업로드 이미지 처리
- [face-gender-annotate](./media-processing/face-gender-annotate/) — 남/여 색상 구분 얼굴 바운딩 박스 표시
- [nsfw-annotate](./media-processing/nsfw-annotate/) — NSFW 감지 결과에 레이블 바운딩 박스 표시
- [pose-brightness-sweep](./media-processing/pose-brightness-sweep/) — 밝기 변형별 YOLO-pose 비교
- [html-animation-to-video](./media-processing/html-animation-to-video/) — HTML 애니메이션을 MP4로 렌더링

#### 메타데이터 / 3D
- [media-inspector](./media-processing/media-inspector/) — ffprobe + exiftool로 메타데이터 조회
- [model-3d-converter](./media-processing/model-3d-converter/) — 3D 에셋 포맷 간 변환

### Media Broadcast

라이브 방송 파이프라인.

- [youtube-live](./media-broadcast/youtube-live/) — 공유 데이터 큐 기반 연속 YouTube Live RTMP 송출

### Web Automation

- [web-scraper](./web-automation/web-scraper/) — CSS/XPath 셀렉터 기반 웹 스크래핑
- [web-browser](./web-automation/web-browser/) — 헤드리스 브라우저 자동화 (CAPTCHA 대응)
- [capture-youtube-video](./web-automation/capture-youtube-video/) — 브라우저 기반 YouTube 재생 캡처

### Text Processing

- [split-text](./text-processing/split-text/) — 오버랩 설정 가능한 텍스트 청킹
- [load-document](./text-processing/load-document/) — PDF/DOCX/HTML 문서 로드 및 청킹 (Docling, pypdf)

### Data Streaming

스트리밍 입출력.

- [video-to-frames](./data-streaming/video-to-frames/) — 비디오 프레임 스트리밍
- [video-to-frames-bulk](./data-streaming/video-to-frames-bulk/) — 디렉터리 내 모든 비디오 프레임 스트리밍
- [youtube-live-chat](./data-streaming/youtube-live-chat/) — YouTube 라이브 채팅 스트리밍
- [data-queue-basic](./data-streaming/data-queue-basic/) — 공유 `data-queue` 기반 생산자/소비자
- [data-queue-audio-playback](./data-streaming/data-queue-audio-playback/) — 워크플로 간 큐 기반 오디오 재생
- [sentence-splitter](./data-streaming/sentence-splitter/) — OpenAI 스트림을 문장 분할기에 연결
- [llm-streaming-voice](./data-streaming/llm-streaming-voice/) — LLM → 문장 분할 → TTS → 큐 재생 엔드투엔드

### Job Flow

워크플로 제어 패턴.

#### Conditional Routing
- [conditional-routing/if](./job-flow/conditional-routing/if/) — `if` 조건 분기
- [conditional-routing/switch](./job-flow/conditional-routing/switch/) — `switch` 분기
- [conditional-routing/random](./job-flow/conditional-routing/random/) — 랜덤 분기
- [canary-rollout](./job-flow/canary-rollout/) — 카나리 롤아웃을 위한 세션 고정 랜덤 라우팅

#### Job 생명주기
- [hook](./job-flow/hook/) — before/after Python hook
- [interrupt](./job-flow/interrupt/) — 인간 승인 게이트

### Workflow Queue

Redis 큐를 통한 분산 워크플로 실행.

- [non-stream](./workflow-queue/non-stream/) — 기본 dispatcher/subscriber 패턴
- [stream](./workflow-queue/stream/) — Redis Streams와 SSE 기반 스트리밍 출력

### MCP Servers

model-compose로 MCP (Model Context Protocol) 서버 구축.

- [korea-dart-mcp](./mcp-servers/korea-dart-mcp/) — Korea DART 공시 정보를 노출하는 MCP 서버
- [slack-bot](./mcp-servers/slack-bot/) — Slack 봇을 위한 MCP 서버
- [audio-processor-mcp](./mcp-servers/audio-processor-mcp/) — DSP 오디오 이펙트를 stdio로 노출하는 MCP 서버

### Integrations

외부 인프라 통합.

#### Channels
- [channels/telegram](./integrations/channels/telegram/) — 웹훅 기반 Telegram 봇

#### Vector Stores
- [vector-store/chroma](./integrations/vector-store/chroma/) — ChromaDB
- [vector-store/milvus](./integrations/vector-store/milvus/) — Milvus

#### Graph Stores
- [graph-store/neo4j](./integrations/graph-store/neo4j/) — Neo4j
- [graph-store/arangodb](./integrations/graph-store/arangodb/) — ArangoDB

#### Key-Value Stores
- [key-value-store/redis](./integrations/key-value-store/redis/) — Redis
- [key-value-store/memory](./integrations/key-value-store/memory/) — 인메모리 키-값 저장소
- [key-value-store/sqlite](./integrations/key-value-store/sqlite/) — SQLite 키-값 저장소

#### Search Engines
- [search-engine/sqlite](./integrations/search-engine/sqlite/) — SQLite FTS

#### Datasets
- [datasets/huggingface](./integrations/datasets/huggingface/) — HuggingFace datasets

#### Gateway (터널)
- [gateway/http-tunnel/ngrok](./integrations/gateway/http-tunnel/ngrok/) — ngrok HTTP 터널
- [gateway/http-tunnel/cloudflare](./integrations/gateway/http-tunnel/cloudflare/) — Cloudflare 터널
- [gateway/http-tunnel/cloudflare-named](./integrations/gateway/http-tunnel/cloudflare-named/) — Cloudflare Named 터널
- [gateway/ssh-tunnel](./integrations/gateway/ssh-tunnel/) — SSH 원격 포트 포워딩

### Runtime

컴포넌트 실행 런타임.

- [process](./runtime/process/) — 네이티브 프로세스
- [embedded](./runtime/embedded/) — 컨트롤러 프로세스 내 임베디드 실행
- [virtualenv-python](./runtime/virtualenv-python/) — Python virtualenv
- [virtualenv-pyenv](./runtime/virtualenv-pyenv/) — pyenv 관리 virtualenv
- [docker-shell](./runtime/docker-shell/) — Docker 컨테이너 내 셸 명령
- [docker-model](./runtime/docker-model/) — Docker 컨테이너 내 로컬 모델
- [docker-custom-image](./runtime/docker-custom-image/) — 커스텀 Docker 이미지 빌드
- [docker-nginx](./runtime/docker-nginx/) — Nginx 컨테이너 정적 파일 서버
- [apple-container](./runtime/apple-container/) — Apple Container 런타임

---

## 🚀 다음 단계

1. 사용 사례에 맞는 카테고리를 둘러보세요
2. 예제를 프로젝트 시작점으로 복사하세요
3. 필요에 맞게 `model-compose.yml`을 수정하세요
4. 자세한 설명은 [User Guide](../docs/user-guide/)를 참고하세요

---

## 🤝 예제 기여하기

공유할 유용한 예제가 있으신가요?

1. `examples/` 아래 적절한 카테고리에 새 디렉터리를 만드세요
2. `model-compose.yml` 파일을 추가하세요
3. 주변 예제의 스타일을 따라 `README.md`, `README.ko.md`, `README.zh-cn.md`를 작성하세요
4. 이 인덱스를 업데이트하세요
5. Pull Request를 보내주세요

---

## 📚 추가 리소스

- [User Guide](../docs/user-guide/) — 종합 문서
- [GitHub Repository](https://github.com/hanyeol/model-compose) — 소스 코드와 이슈

---

## 📖 다른 언어

- **🇬🇧 English**: [English User Guide](README.md)
- **🇨🇳 简体中文**: [简体中文用户指南](README.zh-cn.md)

---

**즐거운 컴포징 되세요! 🎉**
