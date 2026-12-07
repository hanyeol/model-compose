# Ling-3.0-flash를 사용한 Chat Completion (HuggingFace)

이 예제는 내장 HuggingFace `chat-completion` task를 통해 inclusionAI의 Ling-3.0-flash chat 모델을 실행하며, 외부 API가 필요하지 않습니다.

## 개요

이 워크플로우는 비스트리밍 chat completion을 수행합니다:

1. **로컬 Chat 모델**: HuggingFace transformers를 사용해 사전 훈련된 Ling-3.0-flash 모델을 로컬에서 실행합니다.
2. **대화 형식**: 구조화된 대화를 위한 `system` 및 `user` 메시지 역할을 지원합니다.
3. **자동 모델 관리**: 첫 사용 시 모델을 다운로드하고 캐싱합니다.
4. **외부 API 불필요**: 초기 다운로드 이후 완전한 오프라인 chat completion.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능.
- Ling-3.0-flash 가중치를 실행하기에 충분한 시스템 리소스 (GPU에서 bf16/fp16 기준 약 16GB VRAM 권장, 또는 더 작은 하드웨어에서는 양자화 사용).
- `transformers` 및 `torch`가 포함된 Python 환경 (자동 관리).

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/ling/huggingface
   ```

2. 추가 환경 구성 불필요 — 첫 실행 시 모델과 의존성이 자동으로 관리됩니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "You are a helpful AI assistant.",
         "user_prompt": "더 명확한 이메일을 쓰기 위한 세 가지 팁을 알려줘."
       }
     }'
   ```

   **웹 UI 사용:**
   - Web UI 열기: http://localhost:8081
   - system prompt와 user prompt 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "더 명확한 이메일을 쓰기 위한 세 가지 팁을 알려줘."
   }'
   ```

## 컴포넌트 세부사항

### Chat Completion 모델 컴포넌트
- **타입**: `task: chat-completion`을 사용하는 `model` 컴포넌트 (HuggingFace 드라이버)
- **모델**: `inclusionAI/Ling-3.0-flash`
- **파라미터 수**: 약 7B dense (Ling 3.0 라인업의 Flash 등급)
- **VRAM**: bf16/fp16 기준 약 16GB; int8/int4 양자화 시 더 적음
- **라이선스**: inclusionAI 커뮤니티 라이선스 (상업적 사용 전 확인)
- **주요 기능**: 지시 튜닝된 대화형 모델, 강력한 중국어 지원을 포함한 다국어 커버리지, 지연 시간이 최적화된 Flash 등급

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|-----------|------|----------|-------------|
| `system_prompt` | text | 아니오 | 어시스턴트의 역할과 동작을 정의하는 system 메시지 |
| `user_prompt` | text | 예 | 어시스턴트가 응답해야 하는 user 메시지 |

### 출력 형식

| 필드 | 타입 | 설명 |
|-------|------|-------------|
| `generated` | text | user 메시지에 대한 어시스턴트의 응답 |

## 커스터마이징

### 샘플링 파라미터

```yaml
component:
  action:
    messages:
      - role: system
        content: ${input.system_prompt}
      - role: user
        content: ${input.user_prompt}
    params:
      max_length: 2048
      temperature: 0.7
      do_sample: true
```

## 문제 해결

- **메모리 부족**: 더 작은 양자화를 사용하거나, 다른 GPU 작업을 종료하거나, 더 큰 카드로 이동하세요.
- **첫 실행이 느림**: 초기 모델 다운로드와 가중치 로딩에 몇 분이 걸릴 수 있습니다.
- **특정 프롬프트에서 품질이 낮음**: system prompt를 더 엄격하게 하거나 `temperature`를 낮춰보세요.
