# Inkling-Small을 사용한 Chat Completion (vLLM)

이 예제는 내장 `vllm` 드라이버를 통해 Thinking Machines의 Inkling-Small chat 모델을 실행하며, 격리된 가상 환경에서 응답을 제공합니다.

## 개요

이 워크플로우는 비스트리밍 chat completion을 수행합니다:

1. **vLLM 엔진**: 모델은 격리된 `virtualenv` 런타임 내에서 vLLM에 의해 로드되어, 그 의존성 트리가 main model-compose 환경 밖에 머무릅니다.
2. **소형 지시 모델**: `thinkingmachines/Inkling-Small`는 Thinking Machines Inkling 패밀리의 소형 등급으로, 도움이 되는 대화형 응답에 맞게 튜닝되어 있습니다.
3. **표준 Chat 형식**: `system` 프롬프트와 `user` 프롬프트를 받아 전체 응답을 하나의 블록으로 반환합니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 `PATH`에서 사용 가능.
- CUDA 지원 GPU를 강력히 권장합니다. vLLM은 주로 Linux + NVIDIA를 대상으로 하며, macOS/CPU 전용 환경에서는 이 예제가 실행되지 않습니다.
- Python 3.10+ (가상 환경 구성에 사용).

### 환경

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/inkling/vllm
   ```

2. 첫 실행 시 컴포넌트가 `.venv/vllm`을 부트스트랩하고, vLLM을 설치하며, Inkling 가중치를 다운로드합니다. 수동 설정은 필요하지 않습니다.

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
         "user_prompt": "맥베스의 줄거리를 두 문장으로 요약해줘."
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
     "user_prompt": "맥베스의 줄거리를 두 문장으로 요약해줘."
   }'
   ```

## 컴포넌트 세부사항

### Chat Completion 모델 컴포넌트 (vLLM)
- **타입**: `task: chat-completion` 및 `driver: vllm`을 사용하는 `model` 컴포넌트
- **모델**: `thinkingmachines/Inkling-Small`
- **파라미터 수**: 약 3B dense (Inkling 패밀리의 Small 등급)
- **VRAM**: bf16/fp16 추론 시 약 8GB
- **라이선스**: Thinking Machines 커뮤니티 라이선스 (상업적 사용 전 조건 확인)
- **주요 기능**: 지시 수행, 간결하고 도움이 되는 응답, 낮은 지연 시간 추론
- **런타임**: `.venv/vllm`의 `virtualenv`
- **엔진 옵션**:
  - `max_model_len: 2048` — 컨텍스트 윈도우 상한
  - `gpu_memory_utilization: 0.9` — 엔진이 요청할 수 있는 GPU 메모리 비율

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|-----------|------|----------|-------------|
| `system_prompt` | text | 아니오 | 어시스턴트의 동작을 설정하는 system 메시지 |
| `user_prompt` | text | 예 | 어시스턴트가 응답할 user 턴 |

### 출력 형식

| 필드 | 타입 | 설명 |
|-------|------|-------------|
| `generated` | text | 단일 문자열로 된 완성된 어시스턴트 응답 |

## 커스터마이징

### 더 큰 컨텍스트 윈도우

```yaml
component:
  options:
    max_model_len: 8192
```

### 샘플링 파라미터

```yaml
action:
  params:
    temperature: 0.9
    top_p: 0.95
    do_sample: true
```

## 문제 해결

- **CUDA 메모리 부족**: `gpu_memory_utilization` (예: `0.7`) 또는 `max_model_len`을 낮추세요.
- **첫 실행이 느림**: vLLM 설치 및 가중치 다운로드가 첫 부팅 시 발생하며, 이후 실행은 캐시를 재사용합니다.
- **vLLM 설치 실패**: CUDA 툴킷이 vLLM이 지원하는 범위와 일치하는지 확인하세요.
