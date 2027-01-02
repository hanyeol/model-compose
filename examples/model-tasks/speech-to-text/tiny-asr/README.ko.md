# Speech-to-Text TinyASR Model Task 예제

이 예제는 2026년 12월 Telegram이 공개한 INT4 양자화 초경량 음성 인식기인 **TinyASR**를 사용하여 오디오를 일반 텍스트로 전사하는 방법을 보여줍니다. 각 언어 팩은 30–40 MB 크기이며 CPU에서만 동작하기 때문에 소형 인스턴스, 엣지 디바이스, GPU가 없는 환경에서도 실용적으로 사용할 수 있습니다.

## 개요

이 워크플로우는 다음과 같은 로컬 음성-텍스트 전사 기능을 제공합니다:

1. **초소형 풋프린트**: 각 언어 팩의 디스크 용량은 30–40 MB에 불과하며 로딩에 약 50 MB의 RAM만 필요합니다
2. **CPU 전용**: GPU, CUDA, torch 없이 모든 x86-64 및 Apple Silicon 머신에서 동작
3. **언어 팩**: 언어 또는 언어 그룹 단위로 팩이 제공됨 (예: 한국어는 `ko`, 영어/러시아어/우크라이나어는 `en-ru-uk`); 팩은 첫 사용 시 다운로드되어 로컬에 캐시됩니다
4. **단어 단위 타임스탬프**: `return_timestamps`를 활성화하면 단어별 시작/종료 시각을 얻을 수 있음
5. **오프라인 모드**: 로컬 `.tzf.gz` 팩 파일을 `offline: true`와 함께 사용하여 네트워크 접근을 전혀 하지 않을 수 있음
6. **빠른 속도**: 최신 CPU에서 대략 40–120배 실시간 속도로 동작; 대량 배치 전사나 병렬 스트림에 적합

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- Python 3.12 이상 (`tinyasr` 패키지의 최소 요구 버전)
- 언어 팩을 캐시할 충분한 디스크 공간 (팩당 30–40 MB)

### TinyASR을 선택하는 이유

Whisper 계열 모델과 비교했을 때 TinyASR은 "충분히 좋으면서도 매우 작은" 쪽에 위치합니다:

**장점:**
- **크기**: 각 언어 팩이 Whisper-small보다 한 자릿수 작음
- **속도**: GPU 불필요; 동일한 CPU에서 일반적으로 Whisper-large보다 훨씬 빠름
- **프라이버시**: 모든 오디오 처리가 로컬에서 이루어지며 데이터가 머신을 벗어나지 않음
- **낮은 설정 비용**: torch, CUDA 툴킷, Xet 모두 불필요 — `tinyasr` 휠 하나면 끝

**트레이드오프:**
- **정확도 상한**: 깨끗한 내레이션 벤치마크에서는 Whisper-large에 미치지 못함; 전화 음성이나 노이즈가 많은 오디오에 대한 품질은 upstream에서 별도로 측정되지 않음 — 본인의 샘플로 검증 필요
- **라이센스**: `tinyasr` 파이썬 휠은 GPL-3.0-or-later 라이센스이며 model-compose에 기본 설치되지 않음; 명시적으로 설치해야 사용 가능 (`pip install tinyasr`)
- **구간 제한 없음**: `span` (시간 범위 클리핑)이 지원되지 않음; 부분 디코딩이 필요하면 오디오를 외부에서 잘라야 함
- **실시간 토큰 스트림 없음**: `streaming: true`는 토큰을 점진적으로 내보내는 대신 전체 클립이 끝난 후 디코딩된 세그먼트를 다시 발행함

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/speech-to-text/tiny-asr
   ```

2. 선택적 TinyASR 의존성 설치 (GPL-3.0-or-later):
   ```bash
   pip install tinyasr
   ```

3. 추가 환경 구성은 필요 없습니다 — 언어 팩은 첫 실행 시 다운로드되어 로컬에 캐시됩니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/call.wav" \
     -F 'input={"audio": "@audio", "language": "ko"}'
   ```

   **웹 UI 사용:**
   - 웹 UI 열기: http://localhost:8081
   - 오디오 파일 업로드 (MP3, WAV, FLAC, M4A 등)
   - 선택적으로 `language` 지정 — 기본 한국어 팩을 쓰려면 `ko`로 두면 됨
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"audio": "/path/to/call.wav", "language": "ko"}' \
     | jq -r '.transcription' > transcript.txt
   ```

## 컴포넌트 세부사항

### Speech to Text Model 컴포넌트 (기본)
- **유형**: speech-to-text 작업을 사용하는 Model 컴포넌트
- **목적**: 단일 TinyASR 언어 팩을 사용한 로컬 CPU 전사
- **팩**: `ko` (한국어)
- **Family**: tiny-asr
- **기능**:
  - 첫 사용 시 자동 팩 다운로드 및 캐싱
  - 멀티스레드 디코딩을 지원하는 INT4 가중치
  - 로컬 `.tzf.gz` 파일을 사용한 오프라인 모드 옵션

### 모델 정보: TinyASR
- **개발자**: Telegram Messenger (엔진 개발: dkaraush; 2026년 12월 공개)
- **아키텍처**: 커스텀 소형 ASR 엔진, INT4 양자화
- **제공 팩**: 약 35개 팩에 걸쳐 75개 이상의 언어 (예: `ko`, `ja`, `zh`, `en-ru-uk`, `fr-de`, `es-it-pt`)
- **기능**: 팩 내 자동 언어 감지와 선택적 단어 단위 타임스탬프를 포함한 다국어 전사

## 워크플로우 세부사항

### "Speech to Text (TinyASR)" 워크플로우 (기본)

**설명**: CPU 전용 TinyASR 언어 팩으로 오디오를 텍스트로 전사합니다.

#### 작업 흐름

이 예제는 명시적인 작업 없이 단순화된 단일 컴포넌트 구성을 사용합니다.

```mermaid
graph TD
    J1((Default<br/>job))
    C1[TinyASR<br/>component]

    J1 -.-> C1
    C1 -.-> |transcript| J1

    Input((Input)) --> J1
    J1 --> Output((Output))
```

#### 입력 매개변수

| 매개변수 | 유형 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `audio` | audio | 예 | - | 입력 오디오 파일 (MP3, WAV, FLAC, M4A 등) |
| `language` | text | 아니오 | `ko` | 로드된 팩이 인식하는 언어 코드; 생략하면 팩이 자동 감지함 |

#### 출력 형식

| 필드 | 유형 | 설명 |
|-----|------|------|
| `transcription` | text | 단일 일반 텍스트 문자열로 된 전체 전사 결과 |

## 시스템 요구사항

### 최소 요구사항
- **RAM**: 1GB (팩 자체는 약 50MB 사용)
- **디스크 공간**: 언어 팩당 50MB
- **CPU**: x86-64 (glibc 2.28+) 또는 Apple Silicon 머신; 멀티코어가 있으면 처리량에 도움
- **인터넷**: 첫 팩 다운로드에만 필요

### 성능 참고사항
- 첫 실행 시 선택한 언어 팩 다운로드 (30–40 MB)
- 팩이 캐시된 이후에는 모델 로딩이 일반적으로 1초 이내에 완료됨
- CPU 스레드 수는 컴포넌트의 `threads` 필드로 조정 가능

## 사용자 정의

### 다른 언어 팩 선택

`pack` 필드를 TinyASR이 공개한 임의의 코드로 교체할 수 있습니다. 다중 언어 팩은 관련 언어들 간에 가중치를 공유합니다:

```yaml
component:
  type: model
  task: speech-to-text
  driver: custom
  family: tiny-asr
  pack: en-ru-uk       # 영어, 러시아어, 우크라이나어가 하나의 팩에 포함
```

자주 선택되는 팩: `ko`, `ja`, `zh`, `fr-de`, `es-it-pt`, `ar`, `hi-mr-ur`, `en-ru-uk`, `nl-sv-no-da-is-af`.

### 단어 단위 타임스탬프 반환

`return_timestamps`를 켜고 `timestamp_level: word`로 설정하면 단어별 시작/종료 시각을 얻을 수 있습니다:

```yaml
workflow:
  job:
    input: ${input}
    output:
      transcription: ${output as json}

component:
  action:
    audio: ${input.audio as audio}
    language: ${input.language | ko}
    return_timestamps: true
    timestamp_level: word
```

### 로컬 팩을 사용한 오프라인 동작

`pack`을 디스크의 `.tzf.gz` 파일로 지정하고 `offline: true`를 설정하면 로딩 시점에 네트워크 접근을 전혀 하지 않습니다:

```yaml
component:
  type: model
  task: speech-to-text
  driver: custom
  family: tiny-asr
  pack: /opt/tinyasr-packs/ko.tzf.gz
  offline: true
```

### CPU 스레드 튜닝

멀티코어 머신에서 처리량을 높이려면 스레드 수를 올립니다. 단일 디코더는 극단적으로 병렬화 가능한 구조가 아니라서 4 스레드를 넘어서면 수익이 빠르게 체감됩니다:

```yaml
component:
  type: model
  task: speech-to-text
  driver: custom
  family: tiny-asr
  pack: ko
  threads: 4
```

## 문제 해결

### 일반적인 문제

1. **"No module named 'tinyasr'"**: 기본으로 설치되지 않으므로 `pip install tinyasr`로 명시적으로 휠을 설치
2. **팩 다운로드 실패**: 인터넷 연결을 확인; 에어갭 환경이라면 `.tzf.gz` 파일을 직접 받아 로컬 경로로 `offline: true`와 함께 사용
3. **매우 짧은 클립에서 빈 전사 결과**: TinyASR의 내부 VAD가 1초 미만의 입력을 드롭할 수 있음; 오디오를 패딩하거나 상위 단에서 VAD를 비활성화
4. **전화 음성에서의 정확도 저하**: TinyASR은 16 kHz 모노를 기대함; 8 kHz에서 변환할 때 아티팩트가 발생하지 않도록 주의하고, 전사 전에 노이즈 제거 단계를 거치는 것을 고려

### 성능 최적화

- **언어**: `language`를 명시적으로 지정하면 다중 언어 팩 내에서의 감지를 건너뛰게 되어 근소하게 빨라짐
- **스레드**: 사용 가능한 코어 수까지 `threads`를 늘려볼 것; 4 스레드 부근에서 수익이 체감되기 시작함
- **배치**: 대규모 코퍼스는 단일 디코더의 스레드를 늘리는 대신 여러 워크플로우 호출을 병렬로 실행

## 관련 예제

- [speech-to-text](../speech-to-text) — HuggingFace transformers 기반 기본 Whisper
- [speech-to-text-faster-whisper](../speech-to-text-faster-whisper) — CTranslate2 기반의 빠른 장시간 전사
- [speech-to-text-crisper-whisper](../speech-to-text-crisper-whisper) — 단어 단위 타임스탬프를 포함한 그대로-받아쓰기 전사
- [speech-to-text-vibevoice](../speech-to-text-vibevoice) — 화자 식별이 포함된 장시간 전사
