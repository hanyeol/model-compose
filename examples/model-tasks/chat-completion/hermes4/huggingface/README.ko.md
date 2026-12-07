# Nous Hermes 4 채팅 완성 예제

이 예제는 HuggingFace 드라이버에서 Nous Research의 대형 플래그십 어시스턴트 모델 **Nous Hermes 4 405B**로 `chat-completion` 태스크를 실행하는 방법을 보여줍니다.

## 개요

이 워크플로는 비스트리밍 채팅 완성을 수행합니다:

1. **HuggingFace 드라이버**: 기본 드라이버가 `transformers`로 모델을 로드하며, 별도의 런타임은 부트스트랩되지 않습니다.
2. **Hermes 4 405B**: `NousResearch/Hermes-4-405B`는 지시 튜닝된 405B 덴스 채팅 모델로, 강한 조종성, 시스템 프롬프트 준수, 추론 성향으로 알려져 있습니다.
3. **표준 채팅 포맷**: `system` 프롬프트와 `user` 프롬프트를 받아 전체 응답을 하나의 블록으로 반환합니다.

## 사전 준비

### 요구 사항

- `PATH`에서 사용 가능한 model-compose 설치본이 필요합니다.
- **극단적 VRAM 요구**: 풀 정밀도 405B 가중치는 클러스터급 호스트가 필요합니다. 최소 H200 2장, 또는 그에 상응하는 다중 노드 구성 수준입니다. 단일 소비자 GPU로는 이 모델을 로드할 수 없습니다.
- 수백 GB의 디스크 공간이 필요합니다.

### 환경 구성

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/hermes4/huggingface
   ```

2. 최초 실행 시 `transformers`가 Hugging Face Hub에서 가중치를 내려받습니다. 호스팅 배포 시에는 캐시에 미리 받아두어 콜드 스타트를 줄이세요.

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
         "user_prompt": "핵융합 에너지에 대한 간단한 연구 계획을 작성해줘."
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
     "user_prompt": "핵융합 에너지에 대한 간단한 연구 계획을 작성해줘."
   }'
   ```

## 컴포넌트 상세

### Chat Completion 모델 컴포넌트 (HuggingFace)
- **Type**: `model` 컴포넌트, `task: chat-completion`
- **Model**: `NousResearch/Hermes-4-405B`
- **파라미터**: 약 405B 덴스 파라미터
- **라이선스**: Hugging Face Hub의 Nous Research 모델 카드를 확인하세요
- **주요 특징**: 강한 지시 따르기, 조종 가능한 어시스턴트 동작, 추론 중심 튜닝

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

두 GPU 호스트에 맞출 가능성을 높이려면 bfloat16으로 로드:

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

- **CUDA 메모리 부족**: 405B 모델은 단일 소비자 GPU에서 실행할 수 없습니다. H200×2 이상의 다중 GPU 호스트, 가능하면 양자화 체크포인트를 사용하거나, 더 작은 Hermes 릴리스를 먼저 시험해보세요.
- **최초 실행이 느림**: 원본 가중치 다운로드가 지배적인 비용입니다. 운영 환경에서는 캐시를 미리 준비하세요.
- **디스크 압박**: 모델 캐시는 수백 GB의 여유 공간이 있는 볼륨에 두어야 합니다.
