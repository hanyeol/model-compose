# SGLang 텍스트 생성 (SmolLM3-3B) 예제

이 예제는 내장 **SGLang** 드라이버로 `text-generation` 태스크를 실행하는 방법을 보여줍니다. SmolLM3-3B를 전용 가상 환경에 로드하여 원시 프롬프트를 이어 생성합니다.

## 개요

이 워크플로우는 non-streaming 프롬프트 기반 텍스트 생성을 수행합니다:

1. **SGLang 엔진**: 모델이 격리된 `virtualenv` 런타임 내부의 SGLang으로 로드되어 SGLang 의존성이 메인 환경과 분리됩니다.
2. **경량 Base 모델**: `HuggingFaceTB/SmolLM3-3B`(디스크 약 6GB)는 3B 파라미터 causal LM이며, 여기서는 chat template 없이 순수 프롬프트 이어쓰기에 사용됩니다.
3. **프롬프트 기반 형식**: 단일 `prompt` 문자열을 입력받아 이어진 결과를 한 번에 반환합니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 `PATH`에서 사용 가능
- SGLang은 CUDA GPU가 필요 (Linux + NVIDIA). macOS/CPU 전용 환경에서는 실행 불가.
- `context_length: 4096` 기준 fp16 SmolLM3-3B와 KV 캐시를 수용할 약 8GB 이상의 여유 VRAM
- Python 3.10+ (가상 환경 구성용)

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/text-generation/smollm3/sglang
   ```

2. 첫 실행 시 컴포넌트가 `.venv/sglang`을 구성하고 SGLang을 설치한 뒤 SmolLM3 가중치를 다운로드합니다.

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
     -d '{"input": {"prompt": "Once upon a time in a distant galaxy"}}'
   ```

   **웹 UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 프롬프트 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"prompt": "Once upon a time in a distant galaxy"}'
   ```

## 컴포넌트 상세

### Text Generation 모델 컴포넌트 (SGLang)
- **타입**: `model` 컴포넌트, `task: text-generation`, `driver: sglang`
- **모델**: `HuggingFaceTB/SmolLM3-3B` (3B 파라미터, Apache-2.0 라이선스 causal LM)
- **런타임**: `.venv/sglang`의 `virtualenv`
- **엔진 옵션**:
  - `context_length: 4096` — 적당한 GPU에서도 부팅되도록 작게 설정한 context window 상한
  - `mem_fraction_static: 0.85` — 모델과 KV 캐시용으로 예약되는 GPU 메모리 비율

### 왜 SGLang인가
- **구조화된 생성**: SGLang은 구조화된 출력, 제약 디코딩, 다단계 생성 프로그램에 강합니다. 이 프롬프트 이어쓰기 예제를 JSON이나 grammar 제약 파이프라인으로 확장하고 싶을 때 유용합니다.
- **RadixAttention**: 요청 간 prefix 캐싱은 앞부분 프롬프트가 공유되는 워크로드에 유리합니다.

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| `prompt` | text | 예 | 모델이 이어 쓸 초기 텍스트 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 모델이 생성한 이어쓰기 결과 |

## 커스터마이징

### 더 큰 Context Window

```yaml
component:
  options:
    context_length: 32768
```

### 샘플링 파라미터

```yaml
action:
  params:
    temperature: 0.9
    top_p: 0.95
    do_sample: true
```

## 문제 해결

- **CUDA 오류 / 메모리 부족**: `mem_fraction_static`(예: `0.7`) 또는 `context_length`를 낮추거나 더 작은 모델을 사용하세요.
- **첫 실행이 느림**: SGLang 설치와 모델 다운로드가 첫 부팅 시 수행됩니다. 이후 실행은 캐시를 재사용합니다.
- **SGLang 설치 실패**: SGLang 릴리스 노트에서 CUDA + PyTorch 버전 조합을 확인하세요.

## 참고

- `../huggingface/` — HuggingFace 드라이버에서 동일 모델 (SGLang 의존성 없음)
- `../vllm/` — vLLM 드라이버에서 동일 모델
