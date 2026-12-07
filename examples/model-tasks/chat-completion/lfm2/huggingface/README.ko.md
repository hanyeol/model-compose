# LFM2.5로 Chat Completion 실행 (HuggingFace)

이 예제는 Liquid AI의 **LFM2.5-2.6B** chat 모델을 HuggingFace 드라이버의 내장 `chat-completion` 태스크로 로컬에서 실행합니다.

## 개요

1. **로컬 LFM2.5 모델**: HuggingFace transformers로 `LiquidAI/LFM2.5-2.6B`를 로드합니다.
2. **대화형 포맷**: `system` 프롬프트와 `user` 프롬프트를 받아 어시스턴트 응답 전체를 반환합니다.
3. **외부 API 불필요**: 최초 가중치 다운로드 이후 전부 로컬에서 동작합니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 `PATH`에서 사용 가능.
- HuggingFace 계정. LFM2.5 모델 카드에서 액세스 요청 클릭이 필요할 수 있으므로, 토큰을 쓴다면 `HF_TOKEN`을 내보내세요.
- GPU 강력 권장. 약 2.6B 파라미터라 bfloat16 기준 VRAM 약 6-8GB가 필요하고, RAM이 충분하면 CPU에서도 느리게 실행할 수 있습니다.

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/lfm2/huggingface
   ```

2. (선택) HuggingFace 토큰 설정:
   ```bash
   export HF_TOKEN=hf_xxx
   ```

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

   **웹 UI 사용:**
   - http://localhost:8081 을 열고 프롬프트 입력 후 "Run Workflow" 클릭.

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain quantum computing in simple terms."
   }'
   ```

## 컴포넌트 상세

### Chat Completion 모델 컴포넌트

- **계열**: Liquid AI LFM2.5 — Liquid Foundation Model 라인의 두 번째 주요 세대.
- **레포**: `LiquidAI/LFM2.5-2.6B` (instruction-tuned).
- **대략적 파라미터**: 약 2.6B.
- **VRAM**: bfloat16 기준 약 6-8GB, 소비자용 단일 GPU에 적재 가능. 약 8GB+ RAM이면 CPU에서도 느리게 동작합니다.
- **라이선스**: Liquid AI 오픈 라이선스 (모델 카드 참고).
- **주요 특징**: 하이브리드 Liquid 아키텍처 백본, 엣지/단일 GPU 하드웨어에서 효율적, long context, 모델 규모 대비 뛰어난 지시 수행 성능.

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| `system_prompt` | text | 아니오 | 어시스턴트의 행동을 지정하는 system 메시지 |
| `user_prompt` | text | 예 | 어시스턴트가 응답할 user 턴 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 어시스턴트 응답 전체 |

## 문제 해결

- **모델 다운로드 시 401 / 액세스 거부**: HuggingFace 액세스 절차를 완료하지 않았거나 `HF_TOKEN`이 설정되지 않았습니다.
- **메모리 부족**: 정밀도를 낮추거나 LFM 계열의 더 작은 모델을 사용하세요.
- **첫 실행이 느림**: 초기 가중치 다운로드가 수 GB입니다.
