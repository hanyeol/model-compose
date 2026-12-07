# Typed Decision D3 모델 태스크 예제

이 예제는 vllm-sr의 D3-mini 모델을 model-compose의 내장 typed-decision 태스크와 함께 사용하여 원샷 타입드 결정을 수행하는 방법을 보여줍니다. 호출자가 제공한 스키마의 각 질문에 대해 선택된 값과 후보별 확률을 반환하며, 어떠한 자유 형식 텍스트도 생성하지 않습니다.

## 개요

이 워크플로우는 다음과 같은 로컬 구조화된 의사결정 기능을 제공합니다:

1. **타입 안전 출력**: 각 질문은 `noul`(예/아니오), `choice`(N개 명명된 옵션 중 하나), 또는 `score`(순서형 평점 스케일) 중 하나이며, 응답은 반드시 스키마의 값 중 하나임이 보장됩니다
2. **질문별 확률**: 모든 후보에 대한 모델의 보정된 확률을 반환하여 신뢰도 임계값과 기대값 계산에 활용 가능합니다
3. **자유 텍스트 생성 없음**: D3의 joint schema head가 허용된 모든 옵션을 단일 forward pass에서 스코어링합니다. JSON 생성도, chain-of-thought도, 스키마 외 옵션의 환각도 없습니다
4. **요청 시점 스키마**: 질문 세트, 옵션, 지시문이 컴포넌트에 고정되지 않고 호출마다 공급됩니다
5. **이미지 네이티브**: 상태와 함께 선택적 이미지를 전달할 수 있어, 텍스트뿐 아니라 픽셀을 보고 결정할 수 있습니다
6. **로컬 모델 실행**: CUDA(권장), MPS(Apple Silicon), CPU에서 완전히 오프라인으로 실행

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- 지원되는 하드웨어 경로 중 하나:
  - **Linux의 NVIDIA GPU** — 권장. 4.5B BF16 가중치는 ~11 GB VRAM의 소비자용 GPU(RTX 4090, L4, A10G)에 여유있게 적재
  - **Apple Silicon (Darwin arm64)** — 스모크 테스트 가능. CUDA보다 낮은 처리량 예상
  - **CPU** — 지원되지만 느립니다. 스키마 검증 및 오프라인 실험용
- D3-mini 스냅샷을 저장할 디스크 공간 (~9 GB)
- Python 3.10 이상

### D3-mini를 선택하는 이유

D3-mini는 Qwen3.5-4B 위에 0.33B 비전 인코더를 얹고 텍스트/이미지 전반에서 "이 옵션들 중에 골라라" 패턴에 파인튜닝된 4.5B 멀티모달 결정 모델입니다:

**장점:**
- **작은 풋프린트**: BF16 기준 ~11 GB VRAM이면 단일 소비자용 GPU에 적재 가능 — 더 무거운 생성 모델 앞단의 저비용 게이팅 결정으로 실용적
- **타입 안전 출력**: joint schema head가 허용된 옵션 토큰만 스코어링하므로 스키마 밖 옵션이 원리적으로 나올 수 없습니다
- **파싱 불필요**: 응답이 이미 타입드 딕셔너리 — JSON 문법 강제나 복구가 없음
- **단일 forward pass**: 상태와 이미지가 한 번 인코딩되고 모든 질문이 함께 답변됩니다. 같은 상태에 N개 질문을 답하는 비용이 한 개와 거의 같음
- **보정된 확률**: 옵션 로짓에 대한 질문별 softmax가 다운스트림 임계값에 쓸 수 있는 확률을 제공
- **세 가지 질문 형태**: `noul`(예/아니오), `choice`(명명 옵션), `score`(순서 레벨) — 프롬프트 엔지니어링 없이 대부분의 분류 패턴을 커버

**트레이드오프:**
- **Trust Remote Code**: D3-mini는 구현을 HuggingFace 리포 내부에 포함합니다. 드라이버는 로드 시 `trust_remote_code=True`를 전달
- **Transformers 버전 고정**: 모델 카드가 `transformers==5.17.0`을 정확히 고정합니다. virtualenv 런타임이 이를 처리하지만, 공유 환경에서는 충돌을 피하기 위해 별도 venv가 필요할 수 있음
- **원시 로짓 없음**: D3 API는 확률만 반환합니다. `return_logits`는 효과가 없음
- **EXIF 미적용**: 이미지는 EXIF 회전을 적용하지 않고 읽힙니다. 방향 메타데이터가 중요하면 업스트림에서 미리 회전시키세요

### 환경 설정

1. 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/typed-decision/d3
   ```

2. 별도 환경 설정 불필요 — D3-mini 체크포인트와 의존성이 자동으로 관리됩니다. 토큰 인증 HuggingFace 세션이 필요하면 `HF_TOKEN`을 설정하세요. 공개 가중치는 토큰이 필요하지 않습니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용 (텍스트만):**
   ```bash
   # 지원 메시지 트리아지: 긴급 여부, 담당 팀, 1-5 심각도 평가
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "text": "The payment service is down for all customers.",
         "schema": {
           "urgent": {
             "type": "noul",
             "instructions": "Is this an urgent operational incident?",
             "criteria": {
               "true": "A production system is currently unavailable to real users.",
               "false": "Non-blocking issue, question, or feature request."
             }
           },
           "category": {
             "type": "choice",
             "instructions": "Which team owns this?",
             "criteria": {
               "payments": "Billing, checkout, or payment processing.",
               "infra": "Servers, deployment, or platform outages.",
               "product": "UX, feature behavior, or product feedback."
             }
           },
           "severity": {
             "type": "score",
             "instructions": "Rate business impact from 1 (trivial) to 5 (critical).",
             "criteria": [
               "trivial: cosmetic or single-user issue",
               "low: minor inconvenience for a few users",
               "medium: measurable revenue or productivity loss",
               "high: broad customer impact, some workaround exists",
               "critical: total outage with no workaround"
             ]
           }
         }
       }
     }'
   ```

   **API 사용 (이미지 포함):**
   ```bash
   # 스캔된 문서 페이지를 종류별로 분류
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "text": "Classify this scanned page.",
         "image": "https://example.com/page.jpg",
         "schema": {
           "page_kind": {
             "type": "choice",
             "instructions": "What is on this page?",
             "criteria": {
               "photograph": "A full-bleed photo of a person, place, or object.",
               "diagram": "A technical diagram, chart, or schematic.",
               "text": "Mostly paragraphs or tables of printed text.",
               "mixed": "A mix of text and figures with neither dominant."
             }
           }
         }
       }
     }'
   ```

   **웹 UI 사용:**
   - 웹 UI 열기: http://localhost:8081
   - `text`에 판단할 상태를 입력
   - 필요시 `image` 첨부
   - `schema`에 질문별 맵(JSON 객체)을 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "text": "The payment service is down for all customers.",
     "schema": {
       "urgent": {"type": "noul", "instructions": "Urgent incident?"},
       "category": {"type": "choice", "instructions": "Which team owns this?", "criteria": {"payments": "", "infra": "", "product": ""}},
       "severity": {"type": "score", "instructions": "Impact 1-5.", "criteria": ["trivial", "low", "medium", "high", "critical"]}
     }
   }'
   ```

## 컴포넌트 상세

### Typed Decision 모델 컴포넌트 (기본)
- **타입**: typed-decision 태스크를 가진 모델 컴포넌트
- **목적**: 로컬 원샷 타입드 결정과 보정된 후보 확률
- **모델**: vllm-sr/d3-mini (`trust_remote_code=True`로 로드)
- **패밀리**: d3
- **기능**:
  - `huggingface_hub`를 통한 자동 스냅샷 다운로드
  - 컴포넌트의 `device` 설정으로 디바이스 배치 전달 (`auto`, `cuda`, `mps`, `cpu`)
  - 선택적 `precision`은 로드 시 `torch_dtype`으로 전달
  - `noul`, `choice`, `score` 질문 타입별 옵션 확률
  - 상태와 함께 선택적 이미지 수용

### 모델 정보: D3-mini
- **개발자**: vllm-sr
- **베이스**: Qwen3.5-4B에 0.33B 비전 인코더와 타입드 결정용 joint schema head
- **파라미터**: 4.54B
- **파이프라인 태그**: `image-text-to-text`
- **모달리티**: 텍스트(상태)와 선택적 이미지. 기반 모델은 비디오도 수용하지만 태스크 표면은 현재 이미지까지만 노출
- **능력**: `noul`(예/아니오), `choice`(명명 옵션), `score`(순서 레벨)
- **라이선스**: Apache-2.0

## 워크플로우 상세

### "Typed Decision (D3)" 워크플로우 (기본)

**설명**: 상태(와 선택적 이미지)와 질문별 스키마로부터 원샷 타입드 결정을 수행. 질문별로 선택된 값과 후보별 확률을 반환하며, 어떤 자유 형식 텍스트도 생성하지 않습니다.

#### 작업 흐름

이 예제는 명시적 작업 없이 단일 컴포넌트로 구성된 간단한 형태를 사용합니다.

```mermaid
graph TD
    %% Default job (implicit)
    J1((Default<br/>job))

    %% Component
    C1[D3 Typed Decision Model<br/>component]

    %% Job to component connections
    J1 -.-> C1
    C1 -.-> |decision + probabilities| J1

    %% Input/Output
    Input((Input)) --> J1
    J1 --> Output((Output))
```

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `text` | text | 예 | - | 모델이 판단할 상태(비정형 텍스트). |
| `image` | image | 아니오 | - | 상태와 함께 전달되는 선택적 이미지. `text`가 리스트일 때는 상태별로 이미지 리스트를 묶어 전달할 수 있음. |
| `schema` | json | 예 | - | 질문 ID → 질문 스펙 맵: `{type: noul, instructions, criteria?: {true?, false?}}`, `{type: choice, instructions, criteria: {name: description, ...}}`, 또는 `{type: score, instructions, criteria: [level1, level2, ...]}`. |

#### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `decision` | json | 질문별로 선택된 값. |
| `fields` | json | `return_probabilities`가 켜졌을 때 채워지는 질문별 상세 (`fields[qid].scores`). |

응답 본문 예시:

```json
{
  "decision": {"urgent": true, "category": "infra", "severity": "high"},
  "fields": {
    "urgent": {"scores": {"yes": 0.94, "no": 0.06}},
    "category": {"scores": {"payments": 0.31, "infra": 0.58, "product": 0.11}},
    "severity": {"scores": {"trivial": 0.01, "low": 0.03, "medium": 0.09, "high": 0.63, "critical": 0.24}}
  }
}
```

`decision` 값:
- `noul` 질문은 boolean으로 해석 (`p(true) >= 0.5`, true 측 키로 `yes`/`no`도 허용)
- `choice` 질문은 승리한 옵션 이름으로 해석 (D3의 `answer` 필드)
- `score` 질문은 승리한 레벨 이름으로 해석 (D3의 `answer` 필드)

## 시스템 요구사항

### 최소 요구사항
- **RAM**: 16 GB 이상 시스템 메모리
- **VRAM**: 단일 GPU에서 BF16 기준 ~11 GB. 작은 GPU에서는 지연 시간을 감수하고 `device: cpu` 또는 `device_map="auto"`로 폴백 가능
- **디스크 공간**: D3-mini 스냅샷에 ~9 GB
- **CPU**: 최신 멀티코어 프로세서 (토큰화 및 오프로드된 레이어에 사용)
- **인터넷**: 최초 체크포인트 다운로드에만 필요

### 성능 참고사항
- 상태와 이미지는 단일 요청 내에서 한 번 인코딩되어 모든 질문에 재사용. 지연 시간은 질문 수에 대해 sub-linear 확장
- 단일 RTX 4090 (BF16, 최대 1.6 메가픽셀 페이지 이미지 1장, 질문 3개)에서 요청당 지연 시간은 보통 1초 이내
- 업스트림 레퍼런스 서버는 lock으로 요청을 직렬화하지만, model-compose 내부에서 돌리면 워크플로우가 그 병목 없이 입력을 배치 처리 가능
- Apple Silicon 경로도 동작하지만 의도된 배포 대상은 아님

## 커스터마이징

### 디바이스 고정

드라이버는 `device`를 로드된 모델로 전달합니다. `auto`는 가용 가속기 중 최적을 선택하며, 특정 디바이스가 필요하면 오버라이드:

```yaml
component:
  device: cuda                           # 단일 GPU. CUDA가 없으면 에러
  # device: mps                          # Apple Silicon
  # device: cpu                          # 스키마 디버깅 / 오프라인 검증
```

### 정밀도 설정

D3-mini는 `precision`이 설정되지 않으면 모델의 기본 dtype으로 로드됩니다. 로드 시 특정 `torch_dtype`을 쓰려면 설정:

```yaml
component:
  precision: bfloat16                    # bfloat16 | float16 | float32
```

### 다중 상태 배치

동일 스키마에 대해 여러 독립적 결정이 필요하면 `text`에 리스트를 넘기세요. 드라이버가 내부적으로 한 번에 한 호출씩 배치합니다 (D3는 forward pass당 하나의 record를 처리):

```yaml
component:
  action:
    text: ${input.texts}                 # 문자열 리스트
    schema: ${input.schema}
    batch_size: 1
```

컴포넌트의 `max_concurrent_count: 1`을 유지하세요 — D3-mini는 단일 GPU에서 동시 요청 간 메모리를 효율적으로 공유하지 않습니다.

### 고속 어텐션 경로 활성화

업스트림 모델은 선형 어텐션 레이어 가속을 위해 선택적인 `flash-linear-attention` 커널(`causal_conv1d`와 함께)을 지원합니다. 드라이버가 이를 설치하지는 않으며, 지원 플랫폼에서 속도가 필요하면 환경에 추가하세요:

```bash
pip install flash-linear-attention causal_conv1d
```

없으면 D3는 순수 PyTorch 구현으로 폴백하며 경고를 출력합니다.

## 문제 해결

### 일반적인 이슈

1. **체크포인트 다운로드가 느림**: 첫 실행 시 ~9 GB를 가져옵니다. 이후 실행은 `~/.cache/huggingface`의 HuggingFace 캐시를 재사용
2. **로드 시 메모리 부족**: 4.5B BF16은 ~11 GB VRAM이 필요합니다. GPU 메모리가 부족하면 스키마 검증을 위해 `device: cpu`로 전환하세요
3. **Transformers 버전 충돌**: 드라이버가 `transformers==5.17.0`을 고정합니다. virtualenv 런타임이 이를 격리하지만, venv 밖에서 실행하면 `transformers`를 맞춰 재설치하세요
4. **EXIF 회전된 이미지가 옆으로 읽힘**: D3는 EXIF 방향을 적용하지 않고 이미지를 읽습니다. 방향 메타데이터가 중요하면 업스트림에서 미리 회전시키세요

### 성능 최적화

- **GPU 배치**: 충분한 GPU에서는 `device: cuda`로 고정해 device-map 오버헤드를 피하세요
- **요청 동시성**: `max_concurrent_count: 1`을 유지하세요 — 모델은 단일 디바이스에서 지연·메모리 바운드
- **질문 설명**: 더 명확하고 구별되는 옵션 설명이 더 자신 있는 확률을 만듭니다
- **질문 독립성**: D3는 공유 forward pass에서 각 질문을 독립적으로 스코어링. 모델 일치에 의존하지 말고 워크플로우에서 교차 질문 일관성을 강제하세요
