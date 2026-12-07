# 음성-텍스트 변환 예제 (Voxtral Small 24B)

이 예제는 Mistral AI의 Voxtral Small 24B — 다국어 음성+언어 모델 — 로 오디오를 전사합니다. model-compose의 내장 speech-to-text 태스크에서 `voxtral` 아키텍처로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- bfloat16 기준 Voxtral Small 24B에는 48GB 이상 VRAM GPU 권장 (더 작은 카드는 CPU 오프로드/양자화 활용)
- `mistralai/Voxtral-Small-24B-2507`에 접근 가능한 HuggingFace 액세스 토큰
- 최초 모델 다운로드(~48GB)를 위한 인터넷 연결

### 게이트 모델: HuggingFace 액세스 토큰

**Voxtral Small 24B는 게이트된 모델입니다.** 이 예제를 실행하기 전에:

1. https://huggingface.co/mistralai/Voxtral-Small-24B-2507 를 방문해 Mistral 라이선스에 동의하세요.
2. https://huggingface.co/settings/tokens 에서 게이트 모델에 읽기 접근 권한이 있는 HuggingFace 액세스 토큰을 생성하세요.
3. `model-compose`를 실행하는 쉘에서 토큰을 내보내세요:
   ```bash
   export HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

유효한 `HF_TOKEN`이 없으면 최초 가중치 다운로드가 HuggingFace Hub의 401/403 응답으로 실패합니다.

## 실행 방법

1. 서비스 시작:
   ```bash
   HF_TOKEN=hf_xxx model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   # 원어로 전사 (언어 자동 감지)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[audio]=@/path/to/audio.wav"

   # 비영어 오디오를 영어로 번역
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[audio]=@/path/to/korean.wav" \
     -F "input[task]=translate"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 오디오 파일 업로드 (WAV, MP3, FLAC 등)
   - 필요 시 `language`(ISO 639-1 코드) 설정 또는 `task`를 `translate`로 전환
   - "Run Workflow" 클릭

## 컴포넌트 설명

- **모델**: [mistralai/Voxtral-Small-24B-2507](https://huggingface.co/mistralai/Voxtral-Small-24B-2507)
- **아키텍처**: `voxtral` (24B 멀티모달 음성-언어 모델)
- **언어**: 다국어 — 영어, 프랑스어, 스페인어, 독일어, 이탈리아어, 포르투갈어, 힌디어, 아랍어, 중국어에 강함
- **모드**: `transcribe` (원어 유지) 및 `translate` (영어로 출력)
- **라이선스**: Mistral Community License (상업 조건은 모델 카드 확인)

### 입력 파라미터

| 파라미터 | 타입 | 기본값 | 설명 |
|----------|------|--------|------|
| `audio` | audio | — | 전사할 오디오 파일 (WAV, MP3, FLAC 등) |
| `language` | text | (자동) | 원어의 ISO 639-1 코드. 생략 시 자동 감지 |
| `task` | select | `transcribe` | `transcribe`는 원어를 유지, `translate`는 영어로 변환 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `transcription` | json | 세그먼트별 타임스탬프가 포함된 전사 텍스트 |

## 팁

- **장시간 오디오**: Voxtral은 긴 클립을 네이티브로 처리합니다. 30초를 넘는 파일은 자동으로 세그먼트 분할됩니다.
- **코드 스위칭**: `language`를 지정하지 않아도 혼합 언어 오디오가 잘 전사됩니다. 자동 감지가 지배적 세그먼트 언어를 선택합니다.
- **더 작은 변형**: 16GB VRAM을 노린다면 모델을 `mistralai/Voxtral-Mini-3B-2507`(마찬가지로 게이트)로 교체하세요.

## 문제 해결

- **모델 다운로드 시 HTTP 401/403**: `HF_TOKEN`이 없거나 잘못되었거나 HuggingFace에서 라이선스가 승인되지 않았습니다.
- **메모리 부족**: 컴포넌트에 `cpu_offload: model`을 추가하거나, 4-bit 양자화를 활성화하거나, 3B Voxtral-Mini 변형으로 전환하세요.
- **첫 요청이 느림**: 최초 가중치 다운로드(~48GB)와 파이프라인 구성에 수 분이 걸릴 수 있습니다. 이후 실행은 캐시를 재사용합니다.
