# Audio Source Separation Model Task 예제 (SAM-Audio)

이 예제는 model-compose의 `audio-source-separation` 작업과 Meta의 **SAM-Audio** 모델을 사용하여, 대상 소리를 자연어로 설명함으로써 복잡한 오디오 믹스처에서 임의의 소리를 분리하는 방법을 보여줍니다.

## 개요

이 워크플로우는 프롬프트로 설명한 소리만 담긴 WAV 파일을 반환합니다 — 그 외의 모든 소리는 버려집니다:

1. **언어 기반 분리**: 대상 소리를 일반 텍스트로 설명 (예: `thunder`, `man speaking`, `car honking`)
2. **파운데이션 모델 기반 분리**: SAM-Audio-Small을 첫 실행 시 HuggingFace에서 받아 사용 (small 변형은 `float16`로 단일 24GB GPU에 적재 가능)
3. **선택적 시간 앵커링**: 소리가 클립의 특정 구간에만 나타날 때 `{start, end}` 구간으로 대상 범위를 좁힘
4. **선택적 재순위 평가**: 여러 후보를 생성하고 CLAP/Judge 점수가 가장 좋은 것을 선택하여 지연을 대가로 품질 향상

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- **CUDA GPU를 갖춘 Linux x86_64 호스트**, 최소 24GB VRAM (아래 플랫폼/하드웨어 참고사항 참조)
- `facebook/sam-audio-*` 컬렉션 접근이 승인된 HuggingFace 계정 (체크포인트가 게이트 처리되어 있음). 예제에는 `sam-audio-small`이 포함됨
- 프로세스에서 사용 가능한 HuggingFace 토큰 (`hf auth login` 또는 `HF_TOKEN` 환경 변수)

> SAM-Audio는 여러 Git 전용 의존성(`dacvae`, `imagebind`, `perception-models`, CLAP 포크)에 의존합니다. 이 예제는 model-compose의 `virtualenv` 런타임을 사용해 이러한 설치를 전역 Python과 분리합니다. SAM-Audio가 `huggingface_hub<2`, `transformers<5`, `torch<=2.11`을 고정하는데, 이는 대부분의 호스트에 이미 설치된 최신 릴리스와 충돌하기 때문에 필수입니다.

> **플랫폼 참고**: SAM-Audio는 `perception-models`를 통해 `decord`를 끌어오는데, 이 패키지는 `manylinux2010_x86_64`와 `win_amd64` wheel만 제공합니다. Apple Silicon(`macosx_*_arm64`)에서는 설치가 실패합니다. `decord` Windows wheel은 존재하지만, 이 예제가 대상으로 하는 더 넓은 CUDA 툴체인은 Linux를 전제로 합니다. NVIDIA GPU가 장착된 Linux x86_64 호스트를 사용하세요.

> **하드웨어 참고**: SAM-Audio는 DiT 분리기와 함께 PE-AV, ImageBind, CLAP, RoBERTa, DAC-VAE 사이블링 인코더를 적재합니다. `sam-audio-small`조차 CUDA 런타임 외에 **약 22GB VRAM**이 필요하므로, 예제는 단일 24GB 카드에 맞추기 위해 `precision: float16`을 고정하고 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`를 설정합니다. `sam-audio-large`는 24GB에 들어가지 않으니 48GB 이상 GPU에서만 사용하세요.

### 언어 기반 분리가 유용한 이유

전통적인 음악 소스 분리는 믹스를 고정된 스템(보컬 / 드럼 / 베이스 / 기타)으로 쪼갭니다. 오디오 소스 분리는 이를 **설명 가능한 모든** 소리로 일반화합니다:

- **사운드 디자인 정리**: 현장 녹음이나 영화 믹스에서 특정 효과음(비, 박수, 로터 소음)을 뽑아냄
- **데이터셋 큐레이션**: 다운스트림 모델 학습을 위한 대상 소리 클래스 분리
- **접근성 / 번역**: ASR 전에 음성 콘텐츠에서 배경 음악이나 효과음 감쇠
- **창작 리믹스**: 원하는 소리만 남기고 믹스는 버림

참고: SAM-Audio는 *언믹스된 오디오*를 반환하며, 시간 라벨이 아닙니다. 이벤트 경계만 필요하다면 검출 지향 작업을 대신 사용하세요.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 기본 언어 기반 분리. 워크플로우가 WAV를 스트리밍 본문으로 반환하므로
   # `output_only=true`가 필수입니다.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/your/clip.mp3" \
     -F "input={\"audio\": \"@audio\", \"prompt\": \"thunder\"}" \
     -F "output_only=true" \
     -o target.wav

   # 더 높은 품질의 분리 (구간 예측 + 후보 재순위)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/your/clip.mp3" \
     -F "input={\"audio\": \"@audio\", \"prompt\": \"car honking\", \"predict_spans\": true, \"reranking_candidates\": 8}" \
     -F "output_only=true" \
     -o target.wav
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 오디오 파일 업로드 (MP3, WAV, FLAC 등)
   - 대상 소리를 설명하는 짧은 명사구 또는 동사구 입력 (소문자, 예: `thunder`. `Thunder can be heard in the background` 같은 문장 아님)
   - 필요 시 `predict_spans`를 활성화하고 `reranking_candidates`를 높임
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   # 기본 언어 기반 분리
   model-compose run audio-source-separation-with-sam-audio --input '{
     "audio": "/path/to/your/clip.mp3",
     "prompt": "thunder"
   }'

   # 구간 예측과 재순위 포함
   model-compose run audio-source-separation-with-sam-audio --input '{
     "audio": "/path/to/your/clip.mp3",
     "prompt": "car honking",
     "predict_spans": true,
     "reranking_candidates": 8
   }'
   ```

## 컴포넌트 상세

### Audio Source Separation Model 컴포넌트 (기본)

`separator` 컴포넌트는 SAM-Audio-Small을 로컬에 적재하고 분리 액션을 노출합니다. 주요 YAML 키:

- `prompt` — 대상 소리에 대한 자연어 설명. 소문자 명사구/동사구가 학습 분포와 일치하므로, 완전한 문장이 아닌 `thunder`를 사용하세요.
- `params.predict_spans` — `true`일 때 SAM-Audio가 대상 소리의 발생 시점을 자동 검출합니다. 앰비언스가 아닌 이벤트(박수, 경적)에 특히 유용합니다. 지연과 VRAM이 추가로 소요됩니다.
- `params.reranking_candidates` — N개의 후보 분리를 생성하고 내부 순위기에 따라 가장 좋은 것을 선택합니다. `1`이 가장 빠르며, `4-8`은 어려운 입력에서 눈에 띄게 깨끗한 출력을 제공합니다.
- `params.sample_rate` — 반환 오디오의 샘플 레이트를 오버라이드합니다. 기본값은 모델의 네이티브 레이트(48kHz)입니다.

이 컴포넌트는 다음 항목도 받습니다 (예제에는 표시되지 않음):

- `spans` — 대상 소리가 발생하는 명시적 시간 범위. 각 항목은 초 단위의 `{start, end}`이며, 선택적 `polarity: positive | negative`를 가집니다. positive 구간은 대상이 있는 지점을, negative 구간은 그 지점에서 모델을 능동적으로 억제함을 표시합니다. 지정되지 않은 영역은 중립으로 유지됩니다.
- `visual` — 시각적 프롬프팅을 위한 `{video, mask}` 쌍. 비디오 클립과, 분리할 소리의 주체가 되는 시각적 객체를 격리하는 동일 프레임 수의 이진 마스크입니다. 이 모드에서는 `*-tv` 변형(`facebook/sam-audio-large-tv`)을 사용하세요.

### 대체 모델

세 가지 크기 티어와 시각 튜닝 변형을 사용할 수 있습니다:

| 모델 | 변형 | 적합한 용도 |
|---|---|---|
| `facebook/sam-audio-small` | base | 가장 빠름; 더 낮은 VRAM — 이 예제에서 사용 |
| `facebook/sam-audio-base` | base | 균형형 |
| `facebook/sam-audio-large` | base | 범용 최고 품질; 48GB 이상 VRAM 필요 |
| `facebook/sam-audio-*-tv` | tv | 더 나은 대상 정확도와 시각적 프롬프팅 |

YAML의 `model` 키를 바꾸어 다른 모델을 시도하세요. 네 가지 변형 모두 동일한 HuggingFace 컬렉션에서 게이트되므로 한 번의 접근 요청으로 모두 커버됩니다.

## 문제 해결

- **첫 실행 시 "The model repo is gated"**: 모델의 HuggingFace 페이지에서 접근을 요청하고, 토큰이 로드되어 있는지 확인하세요 (`hf auth login` 또는 `HF_TOKEN`).
- **CUDA out of memory**: 제공된 YAML의 `precision: float16`과 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`를 유지하고, `reranking_candidates`를 `1`로 낮추며, `predict_spans`를 비활성화하세요. 24GB 카드에서 SAM-Audio-Small은 약 1GB의 여유만 남기며, 이는 동작 가능한 최솟값입니다. 그래도 OOM이라면 다른 프로세스가 GPU를 점유하지 않도록 비우거나 더 큰 카드로 옮기세요.
- **프롬프트가 무음/노이즈를 반환**: 짧은 소문자 명사구로 바꾸세요 ("a thunderclap"이 아닌 "thunder"). 짧고 앰비언스가 아닌 소리에는 `predict_spans=true` 활성화가 도움이 되는 경우가 많습니다.
- **"Streaming output requires output_only=true"**: 워크플로우가 WAV 본문을 스트림으로 반환합니다. API 요청에 `output_only=true`를 전달하거나(예제에 표시) 이를 자동 처리하는 CLI/WebUI를 사용하세요.
- **MPS / CPU 실행이 실패하거나 멈춤**: SAM-Audio는 CUDA에서만 실용적입니다. 시각 인코더와 DAC-VAE 코덱은 실제 GPU를 전제로 합니다.
- **첫 `up`에 10분 이상 소요**: model-compose가 전용 virtualenv를 프로비저닝하고 SAM-Audio와 사이블링 인코더(ImageBind 4.5GB, PE-AV, CLAP, DAC-VAE, RoBERTa)를 다운로드합니다. 이후 실행은 venv와 HuggingFace 캐시를 재사용합니다.
