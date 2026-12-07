# Mistral Large 4를 사용한 채팅 완성 (vLLM)

이 예제는 Mistral AI의 초대형 MoE 채팅 모델인 **Mistral-Large-4-1T-A52B**를 vLLM으로 실행합니다.

> **매우 큰 하드웨어가 필요합니다.** Mistral Large 4는 대략 **1T 파라미터 MoE, 토큰당 ~52B 활성**입니다. 현실적인 서빙에는 **H100/H200 8장 서버** 또는 동급의 다중 노드 구성이 필요합니다.

## 개요

1. **vLLM 엔진**: `.venv/vllm` 내부에서 vLLM이 모델을 로드합니다.
2. **Trust Remote Code**: 이 모델은 커스텀 모델링 코드를 포함하므로 컴포넌트에서 `trust_remote_code: true`를 활성화합니다.
3. **비스트리밍 채팅**: 전체 응답을 한 번에 반환합니다.

## 준비 사항

### 필수 조건

- `PATH`에서 사용 가능한 model-compose 설치.
- **GPU 클러스터**: NVLink가 장착된 H100 80GB / H200 141GB 급 GPU 8장 권장. 단일 컨슈머 GPU에서는 실행 불가.
- 가중치용 약 1TB 이상 여유 디스크.
- 가상 환경용 Python 3.10+.
- HuggingFace에서 Mistral 라이선스를 수락하고 `HF_TOKEN`을 내보내세요 (저장소는 보통 게이팅).

### 환경

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/mistral-large/vllm
   ```

2. 토큰 설정:
   ```bash
   export HF_TOKEN=hf_xxx
   ```

   최초 실행 시 `.venv/vllm` 부트스트랩, vLLM 설치, 모델 다운로드가 자동으로 진행됩니다.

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

   **웹 UI 사용:** http://localhost:8081.

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "system_prompt": "당신은 유능한 AI 어시스턴트입니다.",
     "user_prompt": "양자 컴퓨팅을 쉬운 말로 설명해 주세요."
   }'
   ```

## 컴포넌트 상세

### 채팅 완성 모델 컴포넌트 (vLLM)

- **패밀리**: Mistral Large 4 (Mistral 플래그십 라인의 4세대, MoE 아키텍처).
- **저장소**: `mistralai/Mistral-Large-4-1T-A52B`.
- **대략적 파라미터 수**: 총 ~1T, 토큰당 ~52B 활성 (MoE).
- **VRAM**: 다중 GPU / 다중 노드. FP8 또는 동급 양자화 강력 권장.
- **라이선스**: Mistral AI 라이선스 (게이팅, 상용 조건은 모델 카드 확인).
- **주요 특징**: 매우 긴 컨텍스트, 강력한 다국어 + 추론 성능, 커스텀 모델링 코드 포함 (`trust_remote_code: true`).

### 엔진 옵션

- `max_model_len: 2048` — 보수적인 기본값. 주의해서 상향.
- `gpu_memory_utilization: 0.9`.
- `trust_remote_code: true` — 아키텍처 정의가 모델 저장소에 있으므로 모델 블록에서 활성화.

### 입력 / 출력

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `system_prompt` | text | 아니오 | 시스템 메시지 |
| `user_prompt` | text | 예 | 사용자 메시지 |

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 어시스턴트의 전체 응답 |

## 문제 해결

- **로드 시 OOM**: 더 많은 GPU에서 텐서 + 전문가 병렬화를 활성화하거나 양자화 변형을 사용하세요.
- **다운로드가 매우 느리거나 멈춤**: 재개 가능한 전송을 사용하고 디스크 공간을 확인하세요.
- **`trust_remote_code` 오류**: 플래그가 모델 블록에 있는지 확인하세요. 이 아키텍처에는 필수입니다.
