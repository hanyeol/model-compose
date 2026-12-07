# Microsoft Phi-4 채팅 완성 예제

이 예제는 HuggingFace 드라이버에서 15B 파라미터 규모의 작지만 강한 추론 모델 **Microsoft Phi-4**로 `chat-completion` 태스크를 실행하는 방법을 보여줍니다.

## 개요

이 워크플로는 비스트리밍 채팅 완성을 수행합니다:

1. **HuggingFace 드라이버**: 기본 드라이버가 `transformers`로 모델을 로드하며, 별도의 런타임은 부트스트랩되지 않습니다.
2. **Phi-4**: `microsoft/phi-4`는 매우 선별된/합성 데이터로 학습된 약 14~15B 덴스 모델입니다. 수학, 코드, 추론에서 자신의 크기 대비 돋보이는 성능을 내면서도 단일 GPU에서 실용적으로 실행할 수 있습니다.
3. **표준 채팅 포맷**: `system` 프롬프트와 `user` 프롬프트를 받아 전체 응답을 하나의 블록으로 반환합니다.

## 사전 준비

### 요구 사항

- `PATH`에서 사용 가능한 model-compose 설치본이 필요합니다.
- 풀 정밀도 기준 약 28~32GB VRAM, bfloat16이면 약 16GB VRAM의 CUDA GPU가 필요합니다. 일반적으로 고급 소비자용 GPU 1장이면 충분합니다.
- 약 28GB 가중치를 저장할 디스크 공간이 필요합니다.

### 환경 구성

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/phi4/huggingface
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
         "user_prompt": "첫 n개의 홀수의 합이 n의 제곱과 같다는 사실을 증명해줘."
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
     "user_prompt": "첫 n개의 홀수의 합이 n의 제곱과 같다는 사실을 증명해줘."
   }'
   ```

## 컴포넌트 상세

### Chat Completion 모델 컴포넌트 (HuggingFace)
- **Type**: `model` 컴포넌트, `task: chat-completion`
- **Model**: `microsoft/phi-4`
- **파라미터**: 약 14~15B 덴스 파라미터
- **라이선스**: Hugging Face Hub의 Microsoft Phi-4 모델 카드를 확인하세요
- **주요 특징**: 파라미터당 강한 수학/코드/추론 성능, 선별 및 합성 데이터 중심 학습, 단일 GPU 친화적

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

추론 중심 과제에서는 낮은 온도가 보통 더 좋습니다:

```yaml
action:
  params:
    temperature: 0.2
    top_p: 0.95
    do_sample: true
```

## 문제 해결

- **CUDA 메모리 부족**: bfloat16으로 전환하거나 커뮤니티의 양자화 체크포인트를 시도하세요.
- **출력이 너무 짧음**: Phi-4는 간결하게 응답하도록 학습되어 있습니다. "단계별로 생각하고 풀이 과정을 보여줘"와 같은 명시적인 시스템 프롬프트로 유도하세요.
- **최초 실행이 느림**: 첫 부팅 시 약 28GB의 가중치가 다운로드되며, 이후 실행은 캐시를 재사용합니다.
