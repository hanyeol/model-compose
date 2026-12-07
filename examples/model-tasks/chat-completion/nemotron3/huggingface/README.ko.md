# NVIDIA Nemotron 3 Super 120B를 사용한 채팅 완성 (FP8, HuggingFace)

이 예제는 FP8 양자화된 대형 MoE 채팅 모델인 **NVIDIA Nemotron 3 Super 120B-A12B**를 HuggingFace 드라이버로 실행합니다.

> **상당한 하드웨어가 필요합니다.** FP8임에도 120B / 12B 활성 MoE는 상당한 GPU 메모리가 필요합니다. H100/H200(80-141GB) 급 GPU 1-2대 이상을 계획하세요.

## 개요

1. **로컬 Nemotron 3 Super**: HuggingFace transformers로 `nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-FP8`을 로드합니다.
2. **FP8 양자화**: 사전 양자화된 FP8 체크포인트로, Hopper 이상의 GPU에서 BF16 대비 품질을 거의 유지하면서 VRAM을 절감합니다.
3. **비스트리밍 채팅**: 시스템 + 사용자 프롬프트, 단일 블록 응답.

## 준비 사항

### 필수 조건

- `PATH`에서 사용 가능한 model-compose 설치.
- 네이티브 FP8 연산을 위한 **Hopper 급 GPU**(H100 / H200) 권장. Ada Lovelace (L40S / RTX 6000 Ada)도 FP8을 지원합니다.
- 총 ~120GB+ GPU 메모리 권장. 다중 GPU 구성이 필요할 가능성이 높습니다.
- HuggingFace 페이지에서 NVIDIA 모델 라이선스를 수락하고 `HF_TOKEN` 설정 (저장소는 보통 게이팅).

### 환경

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/nemotron3/huggingface
   ```

2. 토큰 설정:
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

- **패밀리**: NVIDIA Nemotron 3 (Nemotron Super 계층, 3세대).
- **저장소**: `nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-FP8`.
- **대략적 파라미터 수**: 총 120B, 토큰당 약 12B 활성 (MoE). FP8 양자화됨.
- **VRAM**: 총 ~120GB+. FP8 지원 Hopper 이상 GPU에서 가장 잘 작동.
- **라이선스**: NVIDIA Open Model License (게이팅, 상용 조건은 모델 카드 확인).
- **주요 특징**: 네이티브 FP8, 강력한 추론 + 지시 수행, 엔터프라이즈 지향 정렬.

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

- **401 / 게이팅 접근**: NVIDIA 라이선스를 수락하고 `HF_TOKEN`을 설정하세요.
- **OOM**: GPU를 추가하거나 텐서 병렬화를 활성화하거나, 더 작은 Nemotron 계층을 시도하세요.
- **FP8 미지원**: GPU가 네이티브 FP8을 지원하지 않을 수 있습니다. Hopper 이상으로 업그레이드하거나 BF16 체크포인트를 사용하세요.
