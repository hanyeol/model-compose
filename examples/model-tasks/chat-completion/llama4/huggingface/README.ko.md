# Llama 4 Scout 채팅 완성 예제

이 예제는 HuggingFace 드라이버에서 `chat-completion` 태스크를 **Meta Llama 4 Scout**(활성 파라미터 17B의 Mixture-of-Experts 모델)로 실행하는 방법을 보여줍니다.

## 개요

이 워크플로는 비스트리밍 채팅 완성을 수행합니다:

1. **HuggingFace 드라이버**: 기본 드라이버가 `transformers`로 모델을 로드하며, 별도의 런타임은 부트스트랩되지 않습니다.
2. **Llama 4 Scout 17B 16E**: `meta-llama/Llama-4-Scout-17B-16E-Instruct`는 전문가 16개를 사용하며 토큰당 활성 파라미터가 약 17B로, 합리적인 활성 연산량에서 높은 품질을 제공합니다.
3. **표준 채팅 포맷**: `system` 프롬프트와 `user` 프롬프트를 받아 전체 응답을 하나의 블록으로 반환합니다.

## 사전 준비

### 요구 사항

- `PATH`에서 사용 가능한 model-compose 설치본이 필요합니다.
- 상당한 VRAM을 갖춘 CUDA GPU가 필요합니다(풀 정밀도 가중치의 경우 다중 GPU 강력 권장).
- Llama 4 라이선스에 동의한 Hugging Face 액세스 토큰이 필요합니다. 이 모델은 **게이트 모델**이므로, 서비스 시작 전에 환경에 `HF_TOKEN`(또는 `HUGGING_FACE_HUB_TOKEN`)을 설정해야 합니다.

### 환경 구성

1. Hugging Face 모델 페이지(`meta-llama/Llama-4-Scout-17B-16E-Instruct`)에서 Llama 4 라이선스에 동의합니다.

2. 토큰을 내보냅니다:
   ```bash
   export HF_TOKEN=hf_...
   ```

3. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/llama4/huggingface
   ```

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
         "user_prompt": "Mixture-of-Experts의 라우팅 방식을 설명해줘."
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
     "user_prompt": "Mixture-of-Experts의 라우팅 방식을 설명해줘."
   }'
   ```

## 컴포넌트 상세

### Chat Completion 모델 컴포넌트 (HuggingFace)
- **Type**: `model` 컴포넌트, `task: chat-completion`
- **Model**: `meta-llama/Llama-4-Scout-17B-16E-Instruct`
- **파라미터**: 전문가 16개, 토큰당 활성 약 17B (총 파라미터 수는 훨씬 큼)
- **라이선스**: Meta Llama 4 Community License — **게이트** 모델, Hugging Face에서 동의 필요
- **주요 특징**: 긴 컨텍스트, 지시 튜닝, 다국어 기본 지원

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

더 적은 GPU에 올리기 위해 낮은 정밀도로 로드:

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

- **401 / 게이트 리포 오류**: `HF_TOKEN`이 내보내져 있는지, 해당 계정이 Llama 4 라이선스에 동의했는지 확인하세요.
- **CUDA 메모리 부족**: 더 낮은 정밀도 dtype을 사용하거나, 더 많은 GPU로 분산하거나, 개발 중에는 더 작은 지시 튜닝 모델을 사용하세요.
- **최초 실행이 느림**: 가중치가 크기 때문에 첫 부팅 시 다운로드 시간이 대부분을 차지합니다.
