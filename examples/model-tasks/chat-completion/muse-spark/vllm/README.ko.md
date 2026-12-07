# Muse Spark Open으로 Chat Completion 실행 (vLLM)

이 예제는 대규모 mixture-of-experts 모델인 **Meta Muse Spark Open**을 격리된 가상 환경 안의 vLLM으로 실행합니다.

## 개요

1. **vLLM 엔진**: 모델은 `.venv/vllm` 안의 vLLM으로 로드되어 메인 환경이 vLLM의 무거운 의존성에서 영향을 받지 않습니다.
2. **MoE Chat 모델**: `meta-models/Muse-Spark-Open-816B-A42B`는 Meta의 "Muse" 계열 오픈 웨이트 릴리스로, 전체 파라미터 816B 중 토큰당 약 42B를 활성화하는 희소 MoE입니다.
3. **비스트리밍 Chat**: system 프롬프트와 user 프롬프트를 받아 전체 응답을 한 번에 반환합니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 `PATH`에서 사용 가능.
- 대형 멀티 GPU CUDA 환경. 816B 전체 / 42B 활성 파라미터의 Muse Spark Open은 BF16으로 단일 노드에 올라가지 않으므로 H100급 또는 MI300급 GPU 여러 장에 걸친 tensor-parallel 구성을 준비하세요.
- 가상 환경 구성용 Python 3.10+.

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/muse-spark/vllm
   ```

2. 첫 실행 시 컴포넌트가 `.venv/vllm`을 구성하고 vLLM을 설치한 뒤 Muse Spark 가중치를 다운로드합니다. 초기 다운로드 용량이 매우 크므로 디스크와 대역폭을 충분히 확보하세요.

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
         "user_prompt": "Explain quantum computing in simple terms."
       }
     }'
   ```

   **웹 UI 사용:** http://localhost:8081 을 열고 프롬프트 입력 후 "Run Workflow" 클릭.

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain quantum computing in simple terms."
   }'
   ```

## 컴포넌트 상세

### Chat Completion 모델 컴포넌트 (vLLM)

- **계열**: Meta Muse Spark (Muse 계열의 오픈 웨이트 릴리스).
- **레포**: `meta-models/Muse-Spark-Open-816B-A42B`.
- **대략적 파라미터**: 전체 816B, 토큰당 활성 약 42B (sparse MoE).
- **VRAM**: 멀티 노드/멀티 GPU 전용. 소비자용이나 워크스테이션 GPU 한 장에는 올라가지 않습니다.
- **라이선스**: Meta Muse 커뮤니티 라이선스 (상업적 이용 조건은 모델 카드를 확인하세요).
- **주요 특징**: 큰 expert 풀 대비 낮은 활성 파라미터 비용, 강력한 추론과 다국어 성능, long-context 지원.

### 엔진 옵션

- `max_model_len: 2048` — context window 상한.
- `gpu_memory_utilization: 0.9` — vLLM이 점유할 GPU 메모리 비율.

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| `system_prompt` | text | 아니오 | system 메시지 |
| `user_prompt` | text | 예 | user 턴 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 어시스턴트 응답 전체 |

## 문제 해결

- **로드 시 OOM**: 더 많은 GPU로 tensor-parallel 차수를 늘리거나 `gpu_memory_utilization` / `max_model_len`을 낮추세요.
- **첫 실행이 느림**: vLLM 설치와 매우 큰 MoE 가중치 다운로드가 수행됩니다.
- **Expert routing 경고**: vLLM 버전이 Muse MoE 아키텍처를 지원해야 하며, 모델이 로드되지 않으면 vLLM을 최신으로 업그레이드하세요.
