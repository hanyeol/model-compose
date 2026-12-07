# Gemma 4를 사용한 채팅 완성 (HuggingFace)

이 예제는 구글의 **Gemma 4 E2B Instruct** 모델을 HuggingFace 드라이버의 내장 `chat-completion` 작업으로 로컬에서 실행합니다.

## 개요

1. **로컬 Gemma 4 모델**: HuggingFace transformers를 통해 `google/gemma-4-E2B-it`을 로드합니다.
2. **대화형 포맷**: `system` 프롬프트와 `user` 프롬프트를 받아 어시스턴트의 전체 응답을 반환합니다.
3. **외부 API 없음**: 최초 모델 다운로드 이후 모든 처리가 로컬에서 이루어집니다.

## 준비 사항

### 필수 조건

- `PATH`에서 사용 가능한 model-compose 설치.
- Gemma 4 모델 카드에서 접근 승인을 받은 HuggingFace 계정 (해당 저장소는 **게이팅**되어 있습니다). 컨트롤러 시작 전에 `HF_TOKEN`을 설정하세요.
- GPU 강력 권장. E2B(실효 2B 활성) 계층은 bfloat16 기준 일반적으로 약 6-8GB VRAM이 필요합니다.

### 환경

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/gemma4/huggingface
   ```

2. HuggingFace에서 Gemma 4 라이선스를 수락한 후:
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

### 채팅 완성 모델 컴포넌트

- **패밀리**: Google Gemma 4 (Gemma 오픈 모델의 4세대).
- **저장소**: `google/gemma-4-E2B-it` (instruction-tuned).
- **대략적 파라미터 수**: 토큰당 약 2B 실효 활성 파라미터 (E2B 계층).
- **VRAM**: bfloat16 기준 약 6-8GB. 단일 컨슈머 GPU에 적재 가능.
- **라이선스**: Gemma 이용 약관 (게이팅, HuggingFace에서 수락 필요).
- **주요 특징**: 강력한 다국어 지원, 긴 컨텍스트, 도구 호출 프리미티브, Gemma 안전 정책 기반 정렬.

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `system_prompt` | text | 아니오 | 어시스턴트 동작을 정의하는 시스템 메시지 |
| `user_prompt` | text | 예 | 어시스턴트가 응답해야 할 사용자 메시지 |

### 출력 포맷

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 어시스턴트의 전체 응답 |

## 문제 해결

- **모델 다운로드 시 401 / 접근 거부**: Gemma 라이선스를 수락하지 않았거나 `HF_TOKEN`이 누락된 상태입니다.
- **메모리 부족**: 정밀도를 낮추거나 더 작은 Gemma 4 계층으로 교체하세요.
- **최초 실행이 느림**: 초기 가중치 다운로드가 수 GB에 달합니다.
