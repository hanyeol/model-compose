# DeepSeek V4.1 Flash를 사용한 채팅 완성 (vLLM)

이 예제는 혼합 전문가(MoE) 채팅 모델인 **DeepSeek V4.1 Flash**를 격리된 가상 환경의 vLLM으로 실행합니다.

## 개요

1. **vLLM 엔진**: `.venv/vllm` 내부에서 vLLM이 모델을 로드하므로 무거운 의존성이 메인 환경을 오염시키지 않습니다.
2. **MoE 채팅 모델**: `deepseek-ai/DeepSeek-V4.1-Flash`는 V4.1 라인의 "Flash" 계층으로, MoE 품질을 유지하면서 저지연 서빙에 최적화되었습니다.
3. **비스트리밍 채팅**: 시스템/사용자 프롬프트를 받아 전체 응답을 한 번에 반환합니다.

## 준비 사항

### 필수 조건

- `PATH`에서 사용 가능한 model-compose 설치.
- CUDA 지원 GPU. Flash 계층이 V4.1 중 가장 작지만 여전히 MoE 모델이며 다중 GPU 추론이 유리합니다. 원활한 서빙을 위해 H100급 GPU 1-2대 이상을 권장합니다.
- 가상 환경용 Python 3.10+.

### 환경

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/deepseek-v4/vllm
   ```

2. 최초 실행 시 `.venv/vllm` 부트스트랩, vLLM 설치, DeepSeek 가중치 다운로드가 자동으로 진행됩니다.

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
         "system_prompt": "당신은 유능한 AI 어시스턴트입니다.",
         "user_prompt": "양자 컴퓨팅을 쉬운 말로 설명해 주세요."
       }
     }'
   ```

   **웹 UI 사용:** http://localhost:8081 접속 후 프롬프트 입력, "Run Workflow" 클릭.

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "system_prompt": "당신은 유능한 AI 어시스턴트입니다.",
     "user_prompt": "양자 컴퓨팅을 쉬운 말로 설명해 주세요."
   }'
   ```

## 컴포넌트 상세

### 채팅 완성 모델 컴포넌트 (vLLM)

- **패밀리**: DeepSeek V4.1 (DeepSeek V3의 후속, 희소 MoE 아키텍처).
- **저장소**: `deepseek-ai/DeepSeek-V4.1-Flash`.
- **대략적 파라미터 수**: 수천억 규모의 전체 파라미터 중 토큰당 소수의 전문가만 활성화 (Flash는 가장 가벼운 서빙 계층).
- **VRAM**: 다중 GPU 권장. FP8/BF16 가중치는 단일 컨슈머 카드에 적재되지 않습니다.
- **라이선스**: DeepSeek 라이선스 (연구 및 대다수 상용 사용에 허용적 — 모델 카드 확인).
- **주요 특징**: MoE 라우팅, 강력한 추론·코딩 성능, 긴 컨텍스트 지원.

### 엔진 옵션

- `max_model_len: 2048` — 컨텍스트 창 상한.
- `gpu_memory_utilization: 0.9` — vLLM이 점유할 수 있는 GPU 메모리 비율.

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `system_prompt` | text | 아니오 | 시스템 메시지 |
| `user_prompt` | text | 예 | 사용자 메시지 |

### 출력 포맷

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 어시스턴트의 전체 응답 |

## 문제 해결

- **로드 시 OOM**: 더 많은 GPU로 텐서 병렬화를 활성화하거나 `gpu_memory_utilization` / `max_model_len`을 낮추세요.
- **최초 실행이 느림**: vLLM 설치 + 대용량 MoE 다운로드가 수반됩니다.
