# Xing 4.0으로 Chat Completion 실행 (HuggingFace)

이 예제는 XingChen의 **Xing 4.0 29B-A4B** chat 모델을 HuggingFace 드라이버의 내장 `chat-completion` 태스크로 로컬에서 실행합니다.

## 개요

1. **로컬 Xing 모델**: HuggingFace transformers로 `XingChen-AGI/Xing4.0-29B-A4B`를 로드합니다.
2. **커스텀 아키텍처**: 레포에 자체 모델링 코드가 포함되어 있어 설정에서 `trust_remote_code: true`를 활성화합니다.
3. **희소 MoE**: Xing 4.0 29B-A4B는 토큰당 약 4B 파라미터를 활성화하는 희소 mixture-of-experts 모델입니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 `PATH`에서 사용 가능.
- HuggingFace 계정. Xing 4.0은 공개 다운로드이지만 모델 카드에서 XingChen 커뮤니티 약관 수락이 필요할 수 있습니다.
- GPU 권장. 29B 전체 가중치는 작은 GPU에 올라가지 않으므로 단일 GPU 로딩 시 bfloat16 기준 최소 약 24GB VRAM이 필요하며, 양자화나 tensor parallel 사용을 고려하세요.

### `trust_remote_code: true`에 대해

Xing 4.0 레포는 기본 HuggingFace transformers 아키텍처가 아닌, 가중치와 함께 번들된 Python 파일로 MoE 아키텍처를 정의합니다. `trust_remote_code: true`를 설정하면 로더가 해당 코드를 실행할 수 있습니다. 신뢰할 수 있는 레포에서만 사용하세요.

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/xing/huggingface
   ```

2. (선택) HuggingFace 토큰 설정:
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
         "system_prompt": "You are a helpful AI assistant.",
         "user_prompt": "Explain quantum computing in simple terms."
       }
     }'
   ```

   **웹 UI 사용:**
   - http://localhost:8081 을 열고 프롬프트 입력 후 "Run Workflow" 클릭.

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain quantum computing in simple terms."
   }'
   ```

## 컴포넌트 상세

### Chat Completion 모델 컴포넌트

- **계열**: XingChen Xing 4.0 — XingChen chat 라인의 4세대 릴리스.
- **레포**: `XingChen-AGI/Xing4.0-29B-A4B` (instruction-tuned, sparse MoE).
- **대략적 파라미터**: 전체 약 29B, 토큰당 활성 약 4B.
- **VRAM**: 한 번에 하나의 expert 그룹만 로딩하는 경우 bfloat16 기준 단일 GPU에 약 24GB, 풀 처리량을 내려면 멀티 GPU 권장.
- **라이선스**: XingChen 커뮤니티 라이선스 (상업적 이용 조건은 모델 카드 확인).
- **주요 특징**: 활성 파라미터 비용이 낮은 희소 MoE, 중국어/영어에서 강력, long-context 지원, tool-use 기능.

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| `system_prompt` | text | 아니오 | 어시스턴트의 행동을 지정하는 system 메시지 |
| `user_prompt` | text | 예 | 어시스턴트가 응답할 user 턴 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 어시스턴트 응답 전체 |

## 문제 해결

- **`trust_remote_code` 프롬프트/오류**: 설정에서 이미 `trust_remote_code: true`가 켜져 있으니 꺼지지 않았는지, 그리고 레포의 커스텀 코드를 실행할 수 있도록 transformers가 충분히 최신인지 확인하세요.
- **메모리 부족**: 4-bit 양자화, tensor parallel을 사용하거나 더 작은 XingChen 티어로 교체하세요.
- **첫 실행이 느림**: 디스크 상 약 29B 파라미터의 MoE 가중치 초기 다운로드가 큽니다.
