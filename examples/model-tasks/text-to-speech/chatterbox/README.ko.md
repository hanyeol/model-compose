# 텍스트-음성 변환 예제 (Chatterbox)

이 예제는 Resemble AI의 오픈 가중치 Chatterbox TTS 모델로 로컬에서 영어 음성을 합성합니다. Chatterbox는 CPU/GPU에서 동작하며, 내장 영어 화자뿐 아니라 짧은 참조 오디오로부터의 제로샷 보이스 클로닝을 제공합니다. 여기서는 로드된 동일 모델을 공유하는 두 개의 워크플로로 노출합니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- Chatterbox 실행에 충분한 자원 (권장: 8GB 이상 RAM, GPU 강력 권장)
- 최초 모델 다운로드를 위한 인터넷 연결 (`chatterbox-tts` 패키지가 첫 사용 시 가중치를 받아옵니다)

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 기본 워크플로 실행 — 기본 화자:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Hello from Chatterbox, an open-weight on-device voice."}}' \
     -o output.wav

   # 감정 범위와 CFG 조정
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Oh wow, that was incredible!", "exaggeration": 0.8, "cfg_weight": 0.3}}' \
     -o output.wav
   ```

3. 클로닝 워크플로 실행 — 참조 클립의 음색으로 `text`를 낭독:

   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "workflow_id=clone" \
     -F "ref=@/path/to/speaker.wav" \
     -F 'input={"text": "This is my cloned voice reading a new line.", "reference_audio": "@ref"}' \
     -o output.wav
   ```

   **Web UI 사용:**
   - http://localhost:8081 열기
   - 두 워크플로 중 하나 선택
   - `clone`의 경우 5초 이상의 `reference_audio` 클립 업로드
   - "Run Workflow" 클릭하면 `.wav` 파일을 받습니다

## 컴포넌트 설명

- **모델**: [ResembleAI/chatterbox](https://huggingface.co/ResembleAI/chatterbox)
- **패밀리**: `chatterbox` (custom 드라이버)
- **가중치**: `chatterbox-tts` 패키지가 첫 사용 시 자동 다운로드. YAML의 `model:` 필드는 문서용 포인터 역할만 합니다.
- **백본**: Perth 워터마커를 포함한 0.5B Llama 기반 TTS
- **언어**: 영어
- **샘플링 레이트**: 24 kHz
- **라이선스**: MIT

### 액션

컴포넌트는 로드된 동일 모델을 공유하는 두 액션을 노출합니다:

- `generate-voice` (method: `generate`) — Chatterbox 내장 영어 화자로 `text` 낭독
- `clone-voice` (method: `clone`) — 참조 클립의 음색으로 `text` 낭독 (제로샷)

### 입력 파라미터

#### `generate` 워크플로

| 파라미터 | 타입 | 기본값 | 설명 |
|---------|------|--------|------|
| `text` | text | — | 합성할 텍스트 |
| `exaggeration` | number | 0.5 | 감정 과장 정도. 0.0은 단조롭고, 1.0은 과장된 표현 |
| `cfg_weight` | number | 0.5 | Classifier-free guidance 가중치. 낮을수록 중립적, 높을수록 프롬프트에 엄격 |
| `temperature` | number | 0.8 | 변이를 제어하는 샘플링 온도 |

#### `clone` 워크플로

| 파라미터 | 타입 | 기본값 | 설명 |
|---------|------|--------|------|
| `text` | text | — | 클로닝된 음색으로 합성할 텍스트 |
| `reference_audio` | audio | — | 클로닝할 참조 클립. 5초 이상의 깨끗한 단일 화자 발화 권장 |
| `exaggeration` | number | 0.5 | 위와 동일 |
| `cfg_weight` | number | 0.5 | 위와 동일 |
| `temperature` | number | 0.8 | 위와 동일 |

## 팁

- **참조 길이가 중요**: 깨끗한 단일 화자 오디오 5–15초가 가장 잘 복제됩니다. 잡음이 섞이거나 여러 화자가 포함되면 음색이 흔들립니다.
- **`exaggeration`과 `cfg_weight` 조합**: 매우 표현적인 클로닝(`exaggeration` 0.7–1.0)에서는 `cfg_weight`를 0.3으로 낮춰 과장이 만드는 빠른 발화 속도를 상쇄하세요.
- **GPU 강력 권장**: `device: cuda`로 실시간에 가까운 합성 가능. CPU도 동작하지만 동일 하드웨어에서 Kokoro보다 몇 배 느립니다 — Chatterbox는 82M이 아닌 0.5B 모델입니다.
- **짧은 문장으로 먼저**: 단락을 합성하기 전 한 문장짜리 프롬프트로 `exaggeration` / `cfg_weight` 설정을 검증하세요.

## 문제 해결

- **첫 요청이 느림**: 최초 `from_pretrained` 호출이 Chatterbox 가중치(~1 GB)를 받고 Llama 백본을 워밍업합니다. 이후 호출은 로드된 모델을 재사용합니다.
- **클로닝이 일반적으로 들림**: 참조 클립이 너무 짧거나 잡음이 있거나 여러 화자가 섞여 있습니다. 5초 이상 깨끗한 모노 WAV를 사용하세요.
- **표현 있는 문장에서 속도가 너무 빠름**: `exaggeration`을 유지하면서 `cfg_weight`를 0.3 쪽으로 낮추세요.
- **CUDA 메모리 부족**: Chatterbox는 fp16 기준 약 1 GB와 긴 입력의 활성화 메모리가 필요합니다. `max_concurrent_count`를 낮추고 긴 입력을 문장 단위로 쪼개 호출하세요.

## 관련 예제

- `text-to-speech/kokoro`: CPU에서 빠르게 돌아가는 82M 온디바이스 모델과 큐레이션된 음성
- `text-to-speech/fireredtts3-clone`: 다국어를 지원하는 더 큰 제로샷 클로닝 모델
- `text-to-speech/cosyvoice-clone`: 또 다른 제로샷 클로닝 백본
