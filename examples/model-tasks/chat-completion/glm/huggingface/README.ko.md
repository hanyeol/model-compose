# GLM-4.5 Air를 사용한 채팅 완성 (HuggingFace)

이 예제는 Z.ai의 **GLM-4.5-Air**(GLM-4.5 채팅 모델 패밀리의 소형 변형)를 HuggingFace 드라이버로 실행합니다.

## 개요

1. **로컬 GLM-4.5 모델**: HuggingFace transformers를 통해 `zai-org/GLM-4.5-Air`를 로드합니다.
2. **대화형 포맷**: 시스템 + 사용자 프롬프트, 비스트리밍 응답.
3. **외부 API 없음**: 모델 다운로드 이후 로컬에서 실행됩니다.

## 준비 사항

### 필수 조건

- `PATH`에서 사용 가능한 model-compose 설치.
- bfloat16 기준 GLM-4.5-Air에는 대략 **~20-24GB+ VRAM** GPU 권장. 양자화로 추가 절감 가능.
- Python 환경은 자동으로 관리됩니다.

### 환경

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/glm/huggingface
   ```

2. 일부 GLM 릴리스는 게이팅되어 있습니다. 해당되는 경우 모델 페이지에서 라이선스를 수락하고 `HF_TOKEN`을 설정하세요.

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

### 채팅 완성 모델 컴포넌트

- **패밀리**: Z.ai(구 Zhipu AI) GLM-4.5 시리즈.
- **저장소**: `zai-org/GLM-4.5-Air`.
- **대략적 파라미터 수**: "Air" 계층은 GLM-4.5 패밀리의 소형 멤버로, 대략 수십억 파라미터 수준.
- **VRAM**: bfloat16 기준 약 20-24GB. 고급 컨슈머 또는 전문가용 GPU 한 장에 적재 가능.
- **라이선스**: GLM 라이선스 (상용 조건은 모델 카드 확인).
- **주요 특징**: 강력한 중국어 + 영어 성능, 긴 컨텍스트 지원, 도구 호출.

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

- **401 / 게이팅**: HuggingFace에서 라이선스를 수락하고 `HF_TOKEN`을 설정하세요.
- **메모리 부족**: 4비트 양자화를 사용하거나 accelerate로 오프로딩하세요.
- **최초 실행이 느림**: 초기 가중치 다운로드가 수 GB입니다.
