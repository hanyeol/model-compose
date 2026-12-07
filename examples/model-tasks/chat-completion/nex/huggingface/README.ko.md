# Nex-N2.5 mini를 사용한 Chat Completion (HuggingFace)

이 예제는 내장 HuggingFace `chat-completion` task를 통해 Nex AGI의 Nex-N2.5-mini chat 모델을 실행합니다.

## 개요

이 워크플로우는 비스트리밍 chat completion을 수행합니다:

1. **로컬 Chat 모델**: HuggingFace transformers를 사용해 사전 훈련된 Nex-N2.5-mini 모델을 로컬에서 실행합니다.
2. **대화 형식**: 구조화된 대화를 위한 `system` 및 `user` 메시지 역할을 지원합니다.
3. **자동 모델 관리**: 첫 사용 시 모델을 다운로드하고 캐싱합니다.
4. **원격 코드**: 저장소가 커스텀 모델링 코드를 포함하고 있으므로 `model-compose.yml`에 `trust_remote_code: true`가 설정되어 있습니다. 저장소 게시자를 신뢰할 때만 활성화하세요.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능.
- Nex-N2.5-mini 가중치를 실행하기에 충분한 시스템 리소스 (mini 등급은 bf16/fp16 기준 약 8GB VRAM의 단일 중급 GPU에서 편안하게 실행됩니다).
- `transformers` 및 `torch`가 포함된 Python 환경 (자동 관리).

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/nex/huggingface
   ```

2. 추가 환경 구성 불필요 — 첫 실행 시 모델과 커스텀 모델링 코드가 자동으로 다운로드됩니다.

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
         "user_prompt": "Python을 배우는 사람에게 주말 프로젝트를 추천해줘."
       }
     }'
   ```

   **웹 UI 사용:**
   - Web UI 열기: http://localhost:8081
   - system prompt와 user prompt 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Python을 배우는 사람에게 주말 프로젝트를 추천해줘."
   }'
   ```

## 컴포넌트 세부사항

### Chat Completion 모델 컴포넌트
- **타입**: `task: chat-completion`을 사용하는 `model` 컴포넌트 (HuggingFace 드라이버)
- **모델**: `nex-agi/Nex-N2.5-mini`
- **파라미터 수**: 약 3B dense (Nex-N2.5 패밀리의 mini 등급)
- **VRAM**: bf16/fp16 추론 시 약 8GB; 양자화 시 더 적음
- **라이선스**: Nex AGI 커뮤니티 라이선스 (상업적 사용 전 조건 확인)
- **주요 기능**: 소형 지시 튜닝 어시스턴트, 낮은 지연 시간의 단일 GPU 추론, 저장소에 포함된 커스텀 모델링 클래스
- **원격 코드**: 저장소의 커스텀 클래스를 로드하려면 `trust_remote_code: true`가 필요

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|-----------|------|----------|-------------|
| `system_prompt` | text | 아니오 | 어시스턴트의 역할과 동작을 정의하는 system 메시지 |
| `user_prompt` | text | 예 | 어시스턴트가 응답해야 하는 user 메시지 |

### 출력 형식

| 필드 | 타입 | 설명 |
|-------|------|-------------|
| `generated` | text | user 메시지에 대한 어시스턴트의 응답 |

## 커스터마이징

### 샘플링 파라미터

```yaml
component:
  action:
    messages:
      - role: system
        content: ${input.system_prompt}
      - role: user
        content: ${input.user_prompt}
    params:
      max_length: 2048
      temperature: 0.7
      do_sample: true
```

## 문제 해결

- **원격 코드 에러**: `model:` 아래에 `trust_remote_code: true`가 있는지 확인하세요. 이 설정 없이는 커스텀 모델링 파일이 로드되지 않습니다.
- **메모리 부족**: `max_length`를 낮추거나, 양자화를 적용하거나, 더 큰 GPU로 이동하세요.
- **첫 실행이 느림**: 첫 부팅 시 가중치와 저장소의 Python 모듈을 다운로드하며, 이후 실행은 캐시를 재사용합니다.
