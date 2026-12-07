# 이미지 생성 모델 작업 예제 (Ming-Image 0.2 Design-Layer)

이 예제는 inclusionAI의 Ming-Image 0.2 Design-Layer를 model-compose 내장 image-generation 작업으로 노출하여, 디자인 이미지를 편집 가능한 RGBA 레이어로 분해하는 방법을 보여줍니다.

## 개요

Ming-Image 0.2 Design-Layer는 **레이어 분해**에 특화된 6B 멀티모달 Diffusion Transformer입니다. 합성된 디자인이 주어지면 배경과 `num_layers`개의 전경 레이어를 독립적인 RGBA 이미지로 추출하여, 애니메이션이나 재합성에 바로 사용할 수 있습니다.

이는 베이스 `inclusionAI/Ming-Image-0.2-Design`과는 별개의 체크포인트입니다 (베이스 모델은 text-to-image와 image-edit을 처리). 상류는 `inference_profile.json` capability contract로 이 분리를 강제합니다. text-to-image나 image-edit이 필요하다면 동반 예제 [image-generation-ming-image-design](../image-generation-ming-image-design/)을 참고하세요.

이 저장소의 대부분의 text-to-image 모델과 달리 Ming-Image는 **diffusers 파이프라인이 아닙니다** — 상류 저장소 모듈들을 번들링한 사본으로부터 로드되는 커스텀 `Bailing-MM2` 모델입니다.

## 준비

### 사전 요구 사항

- model-compose가 설치되고 PATH에서 사용 가능해야 합니다.
- CUDA 지원 GPU. 상류 릴리스는 bfloat16 단일 80 GB GPU를 겨냥했습니다. 더 작은 카드에서는 512×512 / 1024×1024를 쓰거나 `cpu_offload: true`를 활성화하면 동작합니다.
- 6B 체크포인트 저장 공간 (bfloat16 기준 ~12 GB + 프로세서 자산).
- `torch`, `transformers (>= 4.49)`, `accelerate`를 설치할 수 있는 Python 환경 — 첫 실행 시 격리된 virtualenv에 자동 설치됩니다.

### 격리된 런타임을 쓰는 이유

Ming-Image는 저장소 자체 모델 코드 파일(`modeling_bailingmm2.py`, `processing_bailingmm2.py` 등)을 패키징 메타데이터와 transformers 버전 핀 없이 배포합니다. 드라이버는 이 파일들을 번들링하고 필요한 transformers / diffusers 핀을 이 컴포넌트의 setup requirements에 추가합니다. 전용 `virtualenv`가 이 핀들이 컨트롤러의 transformers 설치나 동일 compose 파일 내 다른 모델 컴포넌트와 충돌하지 않도록 격리합니다.

### 환경 구성

1. 이 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/image-generation/ming-image-layer
   ```
2. (선택) 호출 시 `width` / `height`를 512×512로 낮추거나, `model-compose.yml`에서 `cpu_offload: true`로 설정하여 VRAM 사용량을 줄일 수 있습니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 최초 시작 시 virtualenv를 생성하고 의존성을 설치하며 약 12 GB의 가중치를 다운로드합니다. 컨트롤러가 준비될 때까지 몇 분 소요됩니다.

2. **워크플로 실행:**

   **API — 레이어 분해:**
   ```bash
   # 앞에서 뒤 순서로 정확히 `num_layers`개의 RGBA 레이어가 반환됩니다.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "output_only=true" \
     -F "input[prompt]=배경, 제품, 타이포그래피 레이어로 분해" \
     -F "input[image]=@/path/to/design.png" \
     -F "input[num_layers]=4"
   ```

   **Web UI:**
   - Web UI 접속: http://localhost:8081
   - 폼을 작성하고 "Run Workflow"를 클릭합니다.

## 설정 레퍼런스

### Component 필드

| 필드                  | 설명                                                                | 기본값                                        |
|-----------------------|---------------------------------------------------------------------|----------------------------------------------|
| `task`                | `image-generation`이어야 합니다.                                     | —                                            |
| `driver`              | `custom`이어야 합니다.                                               | —                                            |
| `family`              | `ming-image`이어야 합니다.                                           | —                                            |
| `preset`              | 이 예제에서는 `layer` (layer_decompose 체크포인트를 선택).           | `design`                                     |
| `model`               | 선택적 체크포인트 override; 생략 시 `preset`에서 자동 결정됩니다.    | `inclusionAI/Ming-Image-0.2-Design-Layer`    |
| `device`              | 연산 디바이스. `cuda`를 강력히 권장합니다.                           | `auto`                                       |
| `attn_implementation` | `eager` (기본값), `sdpa`, 또는 `flash_attention_2`.                  | `eager`                                      |
| `cpu_offload`         | 서브모듈을 GPU와 CPU에 분산해 단일 GPU 환경에서 적재 가능하게 합니다.| `false`                                      |

### Action 필드

| 필드                      | 설명                                                                | 기본값  |
|---------------------------|---------------------------------------------------------------------|---------|
| `prompt`                  | 선택적 텍스트 프롬프트 (상류는 일반 분해에 대해 빈 프롬프트를 허용). | —       |
| `image`                   | 참조 디자인 이미지 (필수).                                          | —       |
| `width` / `height`        | 출력 해상도.                                                         | `1024`  |
| `seed`                    | 랜덤 seed; 비워 두면 호출마다 새로운 샘플.                          | (없음)  |
| `batch_size`              | 입력이 리스트/스트림일 때 배치당 프롬프트 수.                       | `1`     |
| `params.inference_steps`  | 디노이징 스텝 수.                                                    | `12`    |
| `params.guidance_scale`   | Classifier-free guidance scale (Design-Layer 체크포인트는 2.0으로 증류됨). | `2.0` |
| `params.num_layers`       | 반환할 RGBA 레이어 수 (앞에서 뒤 순서).                             | `4`     |

## 참고사항

- **출력 형태**: 워크플로는 정확히 `num_layers`장의 RGBA 레이어를 앞에서 뒤 순서로 반환합니다. 상류 모델은 내부적으로 composite preview 프레임을 하나 더 생성하지만, 드라이버가 상류 CLI와 동일하게 이를 버립니다.
- **체크포인트 프로필**: 드라이버는 시작 시 `inference_profile.json`을 로드합니다. `generation_edit` 체크포인트를 여기 넘기면 첫 `model.generate` 호출에서 `layer-decompose requires a layer_decompose checkpoint` 에러로 실패합니다.
- **라이선스**: Ming-Image 0.2 Design-Layer는 MIT 라이선스로 공개되었습니다. 자세한 사항은 https://huggingface.co/inclusionAI/Ming-Image-0.2-Design-Layer 의 모델 카드를 참조하세요.
- **다국어 프롬프트**: Bailing-MM2 백본은 영어, 중국어, 한국어 프롬프트를 네이티브로 처리합니다.

## 종료

```bash
model-compose down
```
