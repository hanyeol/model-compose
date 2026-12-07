# Reka Flash 3 채팅 완성 예제

이 예제는 HuggingFace 드라이버에서 Reka AI의 21B 범용 채팅 모델 **Reka Flash 3**로 `chat-completion` 태스크를 실행하는 방법을 보여줍니다.

## 개요

이 워크플로는 비스트리밍 채팅 완성을 수행합니다:

1. **HuggingFace 드라이버**: 기본 드라이버가 `transformers`로 모델을 로드하며, 별도의 런타임은 부트스트랩되지 않습니다.
2. **Reka Flash 3**: `RekaAI/reka-flash-3`은 약 21B 파라미터의 지시 튜닝 모델로, 빠른 범용 어시스턴트를 지향하며 다국어 커버리지도 탄탄합니다.
3. **표준 채팅 포맷**: `system` 프롬프트와 `user` 프롬프트를 받아 전체 응답을 하나의 블록으로 반환합니다.

## 사전 준비

### 요구 사항

- `PATH`에서 사용 가능한 model-compose 설치본이 필요합니다.
- 풀 정밀도 기준 약 48GB VRAM의 CUDA GPU(48GB 1장 또는 24GB 2장). 낮은 정밀도로 로드하면 요구량이 줄어듭니다.
- 약 40GB 분량의 가중치를 저장할 디스크 공간이 필요합니다.

### 환경 구성

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/reka-flash/huggingface
   ```

2. 최초 실행 시 `transformers`가 Hugging Face 캐시로 가중치를 내려받습니다.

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
         "user_prompt": "주말 등산 여행 아이디어 세 가지를 알려줘."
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
     "user_prompt": "주말 등산 여행 아이디어 세 가지를 알려줘."
   }'
   ```

## 컴포넌트 상세

### Chat Completion 모델 컴포넌트 (HuggingFace)
- **Type**: `model` 컴포넌트, `task: chat-completion`
- **Model**: `RekaAI/reka-flash-3`
- **파라미터**: 약 21B 덴스 파라미터
- **라이선스**: Hugging Face Hub의 Reka AI 모델 카드를 확인하세요
- **주요 특징**: 빠른 범용 어시스턴트, 다국어 지원, 중급 GPU 환경과 궁합이 좋음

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

### 낮은 정밀도로 로드

```yaml
component:
  options:
    torch_dtype: bfloat16
```

### 샘플링 파라미터

```yaml
action:
  params:
    temperature: 0.7
    top_p: 0.95
    do_sample: true
```

## 문제 해결

- **CUDA 메모리 부족**: bfloat16으로 전환하거나, 사용 가능하다면 양자화 버전을 사용하거나, 두 GPU로 분산하세요.
- **최초 실행이 느림**: 첫 부팅 시 약 40GB의 가중치가 다운로드되며, 이후 실행은 캐시를 재사용합니다.
- **토크나이저/챗 템플릿 오류**: `transformers`를 최신으로 유지하세요. Reka Flash 3는 모델별 채팅 템플릿을 사용합니다.
