# gpt-oss-20b를 사용한 채팅 완성 (HuggingFace)

이 예제는 OpenAI의 `gpt-oss` 시리즈 오픈 가중치 채팅 모델인 **gpt-oss-20b**를 HuggingFace 드라이버로 실행합니다.

## 개요

1. **로컬 OpenAI 오픈 가중치 모델**: HuggingFace transformers를 통해 `openai/gpt-oss-20b`를 로드합니다.
2. **대화형 포맷**: 시스템 + 사용자 프롬프트, 단일 블록 응답.
3. **외부 API 없음**: 다운로드 이후 완전히 로컬에서 실행됩니다.

## 준비 사항

### 필수 조건

- `PATH`에서 사용 가능한 model-compose 설치.
- bfloat16/float16 기준 원활한 추론을 위해 **~40GB+ VRAM** GPU 권장. 양자화로 요구량을 줄일 수 있습니다.
- Python 환경은 자동으로 관리됩니다.

### 환경

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/gpt-oss/huggingface
   ```

2. HuggingFace 모델 페이지의 라이선스를 수락하고 게이팅된 경우 `HF_TOKEN`을 설정하세요.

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

- **패밀리**: OpenAI `gpt-oss` (OpenAI의 오픈 가중치 채팅 모델 시리즈).
- **저장소**: `openai/gpt-oss-20b`.
- **대략적 파라미터 수**: 약 20B 밀집 파라미터.
- **VRAM**: bfloat16 기준 약 40GB. 4비트 양자화 시 약 20-24GB. H100 / A100 (80GB) 한 장이면 여유롭습니다.
- **라이선스**: OpenAI 오픈 가중치 라이선스 (상용 조건은 모델 카드 확인).
- **주요 특징**: Instruction tuning, OpenAI 채팅 포맷 규약(system / user / assistant 역할)에 맞게 정렬.

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `system_prompt` | text | 아니오 | 어시스턴트 동작을 정의하는 시스템 메시지 |
| `user_prompt` | text | 예 | 사용자 메시지 |

### 출력 포맷

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 어시스턴트의 전체 응답 |

## 문제 해결

- **메모리 부족**: bitsandbytes 4비트 로딩을 사용하거나 더 작은 형제 모델을 사용하세요.
- **응답이 느림**: CUDA PyTorch가 설치되었고 GPU가 실제로 사용되는지 확인하세요.
- **최초 다운로드가 긺**: 원본 가중치가 약 40GB입니다.
