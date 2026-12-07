# Cohere Command A 채팅 완성 예제

이 예제는 HuggingFace 드라이버에서 Cohere의 오픈 웨이트 엔터프라이즈 어시스턴트 릴리스인 **Cohere Command A (03-2025)**로 `chat-completion` 태스크를 실행하는 방법을 보여줍니다.

> **라이선스 주의**: Command A는 **CC-BY-NC-4.0**(비상업용) 라이선스로 배포됩니다. 평가와 실험은 가능하지만, 해당 라이선스 하에서는 운영/상업 배포는 허용되지 않습니다.

## 개요

이 워크플로는 비스트리밍 채팅 완성을 수행합니다:

1. **HuggingFace 드라이버**: 기본 드라이버가 `transformers`로 모델을 로드하며, 별도의 런타임은 부트스트랩되지 않습니다.
2. **Command A**: `CohereLabs/c4ai-command-a-03-2025`는 엔터프라이즈 RAG, 에이전트형 툴 사용, 다국어 태스크를 위해 튜닝된 Cohere의 어시스턴트 모델입니다. Hugging Face 조직명이 **CohereForAI**에서 **CohereLabs**로 변경된 점을 유의하세요.
3. **표준 채팅 포맷**: `system` 프롬프트와 `user` 프롬프트를 받아 전체 응답을 하나의 블록으로 반환합니다.

## 사전 준비

### 요구 사항

- `PATH`에서 사용 가능한 model-compose 설치본이 필요합니다.
- 충분한 VRAM을 갖춘 CUDA GPU가 필요합니다. Command A는 대형 덴스 모델이므로 다중 GPU 호스트를 권장합니다.
- 사용 목적에 대해 **CC-BY-NC-4.0** 라이선스 조건에 대한 동의가 필요합니다.

### 환경 구성

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/command-a/huggingface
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
         "user_prompt": "검색 증강 생성(RAG)의 이점을 요약해줘."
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
     "user_prompt": "검색 증강 생성(RAG)의 이점을 요약해줘."
   }'
   ```

## 컴포넌트 상세

### Chat Completion 모델 컴포넌트 (HuggingFace)
- **Type**: `model` 컴포넌트, `task: chat-completion`
- **Model**: `CohereLabs/c4ai-command-a-03-2025`
- **라이선스**: **CC-BY-NC-4.0 (비상업용 전용)**
- **주요 특징**: 강한 다국어 성능, 엔터프라이즈 RAG 및 툴 사용 튜닝, 긴 컨텍스트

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
    temperature: 0.3
    top_p: 0.9
    do_sample: true
```

## 문제 해결

- **CUDA 메모리 부족**: 정밀도를 낮추거나(bfloat16/int8), 더 많은 GPU로 분산하거나, 더 작은 Cohere 릴리스를 선택하세요.
- **저장소를 찾을 수 없음**: 반드시 `CohereLabs/...` 경로를 사용해야 합니다. 이전의 `CohereForAI/...` 조직명은 폐기되었습니다.
- **상업적 사용 불가**: Command A의 CC-BY-NC-4.0 라이선스는 상업 사용을 금지합니다. 수익 창출 제품에는 다른 모델을 선택하세요.
