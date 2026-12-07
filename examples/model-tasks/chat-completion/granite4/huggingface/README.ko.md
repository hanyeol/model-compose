# Granite 4.2로 Chat Completion 실행 (HuggingFace)

이 예제는 IBM의 **Granite 4.2 8B** chat 모델을 HuggingFace 드라이버의 내장 `chat-completion` 태스크로 로컬에서 실행합니다.

## 개요

1. **로컬 Granite 모델**: HuggingFace transformers로 `ibm-granite/granite-4.2-8b`를 로드합니다.
2. **대화형 포맷**: `system` 프롬프트와 `user` 프롬프트를 받아 어시스턴트 응답 전체를 반환합니다.
3. **외부 API 불필요**: 최초 가중치 다운로드 이후 전부 로컬에서 동작합니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 `PATH`에서 사용 가능.
- HuggingFace 계정. Granite 4.2 모델 카드에서 IBM 라이선스 수락이 필요할 수 있으며, 인증이 필요한 경우 `HF_TOKEN`을 설정하세요.
- GPU 강력 권장. 약 8B 파라미터라 bfloat16 기준 VRAM 약 16GB, 4-bit 양자화 시 약 6-8GB가 필요합니다.

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/granite4/huggingface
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

- **계열**: IBM Granite 4.2 — IBM의 엔터프라이즈 중심 오픈 파운데이션 모델 라인.
- **레포**: `ibm-granite/granite-4.2-8b` (instruction-tuned).
- **대략적 파라미터**: 약 8B.
- **VRAM**: bfloat16 기준 약 16GB, 4-bit 양자화 시 약 6-8GB.
- **라이선스**: Apache 2.0 (모델 카드에서 재확인).
- **주요 특징**: 코드 및 엔터프라이즈 문서에서 강한 성능, IBM이 큐레이션한 데이터로 학습, long-context 지원, IBM 에이전트 스택과 맞물리는 tool-use 기능.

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

- **모델 다운로드 시 401 / 액세스 거부**: Granite 라이선스를 수락하지 않았거나 `HF_TOKEN`이 설정되지 않았습니다.
- **메모리 부족**: 4-bit 양자화를 켜거나 더 작은 Granite 티어로 교체하세요.
- **첫 실행이 느림**: 초기 가중치 다운로드가 약 16GB입니다.
