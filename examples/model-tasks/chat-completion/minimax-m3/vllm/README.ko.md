# MiniMax M3 (vLLM) 채팅 완성 예제

이 예제는 내장 **vLLM** 드라이버로 `chat-completion` 태스크를 실행하는 방법을 보여줍니다. **MiniMax M3** 모델을 전용 가상환경에 로드하여 채팅 응답을 생성합니다.

## 개요

이 워크플로는 비스트리밍 채팅 완성을 수행합니다:

1. **vLLM 엔진**: 모델은 격리된 `virtualenv` 런타임 안에서 vLLM이 로드하므로, vLLM의 의존성이 메인 model-compose 환경을 오염시키지 않습니다.
2. **MiniMax M3**: `MiniMaxAI/MiniMax-M3`는 MiniMax AI가 공개한 긴 컨텍스트 MoE 채팅 모델로, 추론과 지시 따르기에 맞게 튜닝되었습니다.
3. **표준 채팅 포맷**: `system` 프롬프트와 `user` 프롬프트를 받아 전체 응답을 하나의 블록으로 반환합니다.

## 사전 준비

### 요구 사항

- `PATH`에서 사용 가능한 model-compose 설치본이 필요합니다.
- 충분한 VRAM을 갖춘 CUDA GPU가 필수입니다. MiniMax M3는 대형 MoE 모델이며, 다중 GPU 호스트를 강력히 권장합니다.
- vLLM은 주로 Linux + NVIDIA를 대상으로 하며, macOS/CPU 전용 환경에서는 이 예제를 실행할 수 없습니다.
- 가상환경 구성에 Python 3.10+ 가 필요합니다.

### 환경 구성

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/minimax-m3/vllm
   ```

2. 최초 실행 시 컴포넌트가 `.venv/vllm`을 부트스트랩하고 vLLM을 설치한 뒤 MiniMax M3 가중치를 내려받습니다. 별도 수동 설정은 필요하지 않습니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "너는 도움이 되는 AI 비서야.",
         "user_prompt": "Mixture-of-Experts 모델의 구조를 요약해줘."
       }
     }'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 시스템 프롬프트와 사용자 프롬프트 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "system_prompt": "너는 도움이 되는 AI 비서야.",
     "user_prompt": "Mixture-of-Experts 모델의 구조를 요약해줘."
   }'
   ```

## 컴포넌트 상세

### Chat Completion 모델 컴포넌트 (vLLM)
- **Type**: `model` 컴포넌트, `task: chat-completion`, `driver: vllm`
- **Model**: `MiniMaxAI/MiniMax-M3` — MiniMax AI의 MoE 채팅 모델
- **주요 특징**: 긴 컨텍스트 윈도, 수학·코드 벤치마크에서의 강한 추론
- **라이선스**: Hugging Face Hub의 모델 카드를 확인하세요
- **Runtime**: `.venv/vllm`의 `virtualenv` — vLLM은 이 안에만 설치됩니다
- **엔진 옵션**:
  - `max_model_len: 2048` — 컨텍스트 윈도 상한
  - `gpu_memory_utilization: 0.9` — 엔진이 점유 가능한 GPU 메모리 비율

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|-----------|------|----------|-------------|
| `system_prompt` | text | 아니오 | 어시스턴트의 동작을 지정하는 시스템 메시지 |
| `user_prompt` | text | 예 | 어시스턴트가 응답해야 할 사용자 턴 |

### 출력 포맷

| 필드 | 타입 | 설명 |
|-------|------|-------------|
| `generated` | text | 단일 문자열로 반환되는 어시스턴트의 전체 응답 |

## 커스터마이즈

### 더 큰 컨텍스트 윈도

```yaml
component:
  options:
    max_model_len: 32768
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

- **CUDA 메모리 부족**: `gpu_memory_utilization` 또는 `max_model_len`을 낮추거나, 여러 GPU 간 텐서 병렬을 활성화하세요.
- **최초 실행이 느림**: vLLM 설치와 큰 MoE 가중치 다운로드가 최초 부팅 시 발생하며, 이후 실행은 캐시를 재사용합니다.
- **vLLM 설치 실패**: 사용 중인 CUDA 툴킷이 vLLM 릴리스 노트의 지원 범위에 포함되는지 확인하세요.
