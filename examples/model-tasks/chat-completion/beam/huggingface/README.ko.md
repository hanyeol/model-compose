# Reflection Beam-1.0을 사용한 Chat Completion (HuggingFace)

이 예제는 내장 HuggingFace `chat-completion` task를 통해 Reflection의 Beam-1.0-501B-A23B chat 모델을 실행합니다.

## 개요

이 워크플로우는 비스트리밍 chat completion을 수행합니다:

1. **로컬 Chat 모델**: HuggingFace transformers를 사용해 사전 훈련된 Beam-1.0 모델을 로컬에서 실행합니다.
2. **대화 형식**: 구조화된 대화를 위한 `system` 및 `user` 메시지 역할을 지원합니다.
3. **자동 모델 관리**: 첫 사용 시 모델을 다운로드하고 캐싱합니다.
4. **원격 코드**: 저장소가 커스텀 MoE 모델링 클래스를 포함하고 있으므로 `model-compose.yml`에 `trust_remote_code: true`가 설정되어 있습니다. 저장소 게시자를 신뢰할 때만 활성화하세요.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능.
- 상당한 하드웨어가 필요합니다. Beam-1.0은 토큰당 활성 파라미터 약 23B를 가진 총 501B 파라미터 mixture-of-experts 모델입니다. 전정밀도 추론에는 멀티 GPU (예: 8x H100 80GB) 또는 공격적인 양자화가 사실상 필요합니다.
- `transformers` 및 `torch`가 포함된 Python 환경 (자동 관리).

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/beam/huggingface
   ```

2. 추가 환경 구성 불필요 — 충분한 VRAM과 디스크 (수백 GB의 모델 파일)만 있으면 됩니다.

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
         "user_prompt": "언어 모델의 자기 성찰 한계에 관한 짧은 에세이의 개요를 잡아줘."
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
     "user_prompt": "언어 모델의 자기 성찰 한계에 관한 짧은 에세이의 개요를 잡아줘."
   }'
   ```

## 컴포넌트 세부사항

### Chat Completion 모델 컴포넌트
- **타입**: `task: chat-completion`을 사용하는 `model` 컴포넌트 (HuggingFace 드라이버)
- **모델**: `reflection/Beam-1.0-501B-A23B`
- **파라미터 수**: 총 501B, 토큰당 활성 약 23B (sparse mixture-of-experts)
- **VRAM**: 수백 GB 수준의 가중치 예상; 실용적인 추론에는 멀티 GPU 샤딩 또는 공격적인 양자화 (int4/int8) 필요
- **라이선스**: Reflection 커뮤니티 라이선스 (상업적 사용 전 조건 확인)
- **주요 기능**: 자기 성찰 지향 훈련이 포함된 대형 MoE, 강력한 추론 및 작문 품질, 긴 컨텍스트 대화
- **원격 코드**: 저장소의 커스텀 MoE 클래스를 로드하려면 `trust_remote_code: true`가 필요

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

- **원격 코드 에러**: `model:` 아래에 `trust_remote_code: true`가 있는지 확인하세요. 이 설정 없이는 MoE 모델링 파일이 로드되지 않습니다.
- **메모리 부족**: 이 체크포인트는 매우 큽니다. 동일 가중치의 양자화 릴리스를 사용하거나, GPU에 샤딩하거나, 호스팅된 추론 엔드포인트로 이동하세요.
- **첫 실행이 느림**: 첫 부팅 시 수백 GB의 가중치와 커스텀 모듈을 다운로드합니다. 인내심을 가지고 HuggingFace 캐시가 빠른 저장소에 있는지 확인하세요.
