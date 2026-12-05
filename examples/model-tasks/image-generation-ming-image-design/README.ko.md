# 이미지 생성 모델 작업 예제 (Ming-Image 0.2 Design)

이 예제는 inclusionAI의 Ming-Image 0.2 Design을 model-compose 내장 image-generation 작업으로 노출하여, 고해상도 디자인 이미지 생성·편집을 수행하는 방법을 보여줍니다.

## 개요

Ming-Image 0.2 Design은 6B 멀티모달 Diffusion Transformer로, 비주얼 디자인 — 이커머스 히어로 이미지, UI 초안, 공간 렌더링, 웹 레이아웃 — 에 특화되어 있습니다. 이 체크포인트가 지원하는 두 가지 모드를 각각 별도 워크플로로 연결합니다:

1. **텍스트-투-이미지 (`generate`)**: 자연어 프롬프트로부터 2K급 디자인 이미지를 생성합니다. 체크포인트는 2048×2048을 프로덕션 기본으로, 1024×1024는 빠른 반복 작업용으로 튜닝되어 있습니다.
2. **이미지 편집 (`edit`)**: 참조 이미지와 지시 프롬프트를 기반으로 기존 디자인을 재작성합니다.

디자인을 편집 가능한 레이어로 분해하려면 상류에서 별도로 배포하는 `inclusionAI/Ming-Image-0.2-Design-Layer` 체크포인트가 필요합니다 — 동반 예제 [image-generation-ming-image-layer](../image-generation-ming-image-layer/)를 참고하세요.

이 저장소의 대부분의 text-to-image 모델과 달리 Ming-Image는 **diffusers 파이프라인이 아닙니다** — 상류 저장소 모듈들을 번들링한 사본으로부터 로드되는 커스텀 `Bailing-MM2` 모델입니다.

## 준비

### 사전 요구 사항

- model-compose가 설치되고 PATH에서 사용 가능해야 합니다.
- CUDA 지원 GPU. 상류 릴리스는 2048×2048 기본 워크플로를 bfloat16으로 단일 80 GB GPU에서 검증했습니다. 더 작은 카드에서는 1024×1024를 쓰거나 `cpu_offload: true`를 활성화하면 동작합니다.
- 6B 체크포인트 저장 공간 (bfloat16 기준 ~12 GB + 프로세서 자산).
- `torch`, `transformers (>= 4.49)`, `accelerate`를 설치할 수 있는 Python 환경 — 첫 실행 시 격리된 virtualenv에 자동 설치됩니다.

### 격리된 런타임을 쓰는 이유

Ming-Image는 저장소 자체 모델 코드 파일(`modeling_bailingmm2.py`, `processing_bailingmm2.py` 등)을 패키징 메타데이터와 transformers 버전 핀 없이 배포합니다. 드라이버는 이 파일들을 번들링하고 필요한 transformers / diffusers 핀을 이 컴포넌트의 setup requirements에 추가합니다. 전용 `virtualenv`가 이 핀들이 컨트롤러의 transformers 설치나 동일 compose 파일 내 다른 모델 컴포넌트와 충돌하지 않도록 격리합니다.

### 환경 구성

1. 이 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/image-generation-ming-image-design
   ```
2. (선택) 호출 시 `width` / `height`를 1024×1024로 낮추거나, `model-compose.yml`에서 `cpu_offload: true`로 설정하여 VRAM 사용량을 줄일 수 있습니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 최초 시작 시 virtualenv를 생성하고 의존성을 설치하며 약 12 GB의 가중치를 다운로드합니다. 컨트롤러가 준비될 때까지 몇 분 소요됩니다.

2. **워크플로 실행:**

   **API — 텍스트-투-이미지 (기본 워크플로):**
   ```bash
   # 최소 호출 — 2048×2048 랜딩 페이지 히어로 이미지.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "Flow라는 생산성 앱의 랜딩 페이지, 부드러운 그라디언트 배경, 흐르는 리본 히어로 일러스트"}}' \
     -o output.png

   # seed 고정으로 1024×1024 빠른 반복.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "스니커즈 신상 발매 미니멀 이커머스 배너, 제품 측면 샷, 굵은 타이포그래피", "width": 1024, "height": 1024, "seed": 42}}' \
     -o output.png
   ```

   **API — 이미지 편집:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/edit/runs \
     -F "output_only=true" \
     -F "input[prompt]=헤드라인을 '더 빠르게 디자인하세요'로 바꾸고 그라디언트를 틸/인디고로 변경" \
     -F "input[image]=@/path/to/original.png" \
     -o edited.png
   ```

   **Web UI:**
   - Web UI 접속: http://localhost:8081
   - 워크플로 탭(`generate`, `edit`) 중 하나를 선택합니다.
   - 폼을 작성하고 "Run Workflow"를 클릭합니다.

## 설정 레퍼런스

### Component 필드

| 필드                  | 설명                                                                | 기본값             |
|-----------------------|---------------------------------------------------------------------|--------------------|
| `task`                | `image-generation`이어야 합니다.                                     | —                  |
| `driver`              | `custom`이어야 합니다.                                               | —                  |
| `family`              | `ming-image`이어야 합니다.                                           | —                  |
| `preset`              | 체크포인트 계열: `design` (generate + edit) 또는 `layer` (decompose). | `design`           |
| `model`               | 선택적 체크포인트 override; 생략 시 `preset`에서 자동 결정됩니다.    | 상류 저장소        |
| `device`              | 연산 디바이스. `cuda`를 강력히 권장합니다.                           | `auto`             |
| `attn_implementation` | `eager` (기본값), `sdpa`, 또는 `flash_attention_2`.                  | `eager`            |
| `cpu_offload`         | 서브모듈을 GPU와 CPU에 분산해 단일 GPU 환경에서 적재 가능하게 합니다.| `false`            |

### Action 필드

| 필드                      | 설명                                                                | 기본값  |
|---------------------------|---------------------------------------------------------------------|---------|
| `prompt`                  | 텍스트 프롬프트 (리스트/스트림 가능).                               | —       |
| `image`                   | 참조 이미지 (`edit`에 필수).                                        | —       |
| `width` / `height`        | 출력 해상도.                                                         | `2048`  |
| `num_return_images`       | 프롬프트당 반환 이미지 수 (seed를 어긋나게 하여 반복 호출).         | `1`     |
| `seed`                    | 랜덤 seed; 비워 두면 호출마다 새로운 샘플.                          | (없음)  |
| `batch_size`              | 입력이 리스트/스트림일 때 배치당 프롬프트 수.                       | `1`     |
| `params.inference_steps`  | 디노이징 스텝 수.                                                    | `12`    |
| `params.guidance_scale`   | Classifier-free guidance scale (Design 체크포인트는 1.0으로 증류됨).| `1.0`   |

## 참고사항

- **호출당 이미지 1장**: Ming-Image는 `model.generate` 호출마다 이미지 한 장을 생성합니다. `num_return_images > 1`을 요청하면 드라이버가 seed를 어긋나게(`seed`, `seed+1`, …) 하며 반복합니다. 추가 이미지 하나당 전체 forward pass가 한 번 더 실행됩니다.
- **라이선스**: Ming-Image 0.2 Design은 MIT 라이선스로 공개되었습니다. 자세한 사항은 https://huggingface.co/inclusionAI/Ming-Image-0.2-Design 의 모델 카드를 참조하세요.
- **다국어 프롬프트**: Bailing-MM2 백본은 영어, 중국어, 한국어 프롬프트를 네이티브로 처리합니다.

## 종료

```bash
model-compose down
```
