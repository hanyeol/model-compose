# vLLM 텍스트 생성 (Qwen3-0.6B) 예제

이 예제는 내장 **vLLM** 드라이버로 `text-generation` 태스크를 실행하는 방법을 보여줍니다. Qwen3-0.6B를 전용 가상 환경에 로드하여 원시 프롬프트를 이어 생성합니다.

## 개요

이 워크플로우는 non-streaming 프롬프트 기반 텍스트 생성을 수행합니다:

1. **vLLM 엔진**: 모델이 격리된 `virtualenv` 런타임 내부의 vLLM으로 로드되므로, vLLM 의존성 트리가 메인 model-compose 환경과 분리됩니다.
2. **초소형 Qwen3 변형**: `Qwen/Qwen3-0.6B`(디스크 약 1.2GB)는 Qwen3 체크포인트 중 가장 작으며, 확장 전에 vLLM 드라이버를 빠르게 점검하기에 적합합니다.
3. **프롬프트 기반 형식**: 단일 `prompt` 문자열을 입력받아 이어진 결과를 한 번에 반환합니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 `PATH`에서 사용 가능
- CUDA 지원 GPU 강력 권장. vLLM은 주로 Linux + NVIDIA 환경 대상 — macOS/CPU 전용 환경에서는 실행 불가.
- `max_model_len: 2048` 기준 fp16 Qwen3-0.6B와 KV 캐시를 수용할 약 3GB 이상의 여유 VRAM
- Python 3.10+ (가상 환경 구성용)

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/text-generation/qwen3/vllm
   ```

2. 첫 실행 시 컴포넌트가 `.venv/vllm`을 구성하고 vLLM을 설치한 뒤 Qwen3 가중치를 다운로드합니다. 수동 설정이 필요 없습니다.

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
     -d '{"input": {"prompt": "The three laws of robotics are"}}'
   ```

   **웹 UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 프롬프트 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"prompt": "The three laws of robotics are"}'
   ```

## 컴포넌트 상세

### Text Generation 모델 컴포넌트 (vLLM)
- **타입**: `model` 컴포넌트, `task: text-generation`, `driver: vllm`
- **모델**: `Qwen/Qwen3-0.6B` (0.6B 파라미터, Apache-2.0 라이선스 causal LM)
- **런타임**: `.venv/vllm`의 `virtualenv` — vLLM은 그 안에만 설치됩니다
- **엔진 옵션**:
  - `max_model_len: 2048` — context window 상한. 프롬프트와 출력이 길어지면 늘리세요.
  - `gpu_memory_utilization: 0.9` — 엔진이 사용할 GPU 메모리 비율

### 왜 vLLM인가
- **처리량**: PagedAttention과 continuous batching으로 동시 요청이 쌓이면 단순 HuggingFace generate보다 높은 tokens/sec을 제공합니다.
- **결정론적 설정**: 격리된 virtualenv로 vLLM의 무거운 의존성 트리가 메인 환경을 침범하지 않습니다.

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| `prompt` | text | 예 | 모델이 이어 쓸 초기 텍스트 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 모델이 생성한 이어쓰기 결과 |

## 커스터마이징

### 더 큰 Qwen3 변형

```yaml
component:
  model: Qwen/Qwen3-1.7B  # 또는 Qwen/Qwen3-4B 등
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

- **CUDA 오류 / 메모리 부족**: `gpu_memory_utilization`(예: `0.7`) 또는 `max_model_len`을 낮추거나 0.6B 변형을 그대로 사용하세요.
- **첫 실행이 느림**: vLLM 설치와 모델 다운로드가 첫 부팅 시 수행됩니다. 이후 실행은 캐시를 재사용합니다.
- **vLLM 설치 실패**: 사용 중인 CUDA toolkit이 vLLM 릴리스 노트의 지원 범위에 들어가는지 확인하세요.

## 참고

- `../huggingface/` — HuggingFace 드라이버에서 동일 모델 (vLLM 의존성 없음)
- `../sglang/` — SGLang 드라이버에서 동일 모델
