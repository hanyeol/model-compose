# 이미지-3D 가우시안 스플랫 예제 (Idol)

이 예제는 model-compose의 내장 `image-to-3d` 태스크를 통해 **Idol**(speridlabs)로 단일 이미지를 3D 가우시안 스플랫으로 변환하는 방법을 보여줍니다.

## 개요

Idol은 한 장의 2D 이미지에서 3D Gaussian Splatting 자산(`.ply`)을 생성합니다. 메시 기반 image-to-3D 모델과 달리 출력이 지향성 가우시안들의 집합이므로 브라우저 기반 뷰어(SparkJS, SuperSplat, Three.js)에서 깔끔하게 렌더링되고 인터랙티브 씬에 잘 합성됩니다.

이 워크플로우는 다음을 제공합니다:

1. **로컬 단일 이미지 가우시안 스플랫 생성**: flow-matching DiT + 옥트리 디코더 + 가우시안 디코더가 외부 API 없이 end-to-end로 실행됩니다.
2. **높은 가우시안 상한**: `num_gaussians`를 `[32768, 1048576]`(32의 배수로 내림) 범위에서 자유 설정 — 백만 개 상한은 머리카락·식물·부드러운 실루엣에 유용합니다.
3. **두 가지 입력 모드**: `synthetic`(렌더·생성 이미지, 타이트 크롭 1.2)과 `real`(사진, 넓은 크롭 1.7). 피사체에 맞게 선택합니다.
4. **배경 제거 내장**: BiRefNet이 파이프라인 일부로 로드되므로 복잡한 배경도 flow 모델이 보기 전에 자동으로 제거됩니다.
5. **비게이트 인코더 미러**: 업스트림 DINOv3·FLUX.2 VAE 인코더는 Hugging Face 게이트 리포지터리입니다. 아래 기본 설정은 커뮤니티 미러를 사용하므로 평범한 HF 계정으로도 접근 신청 왕복 없이 파이프라인을 실행할 수 있습니다.
6. **선택적 fast CUDA 샘플러**: `fast: true`로 전환하면 fused CUDA 커널 경로(`kernels==0.19.0` + Ampere+)로 바꿔 소비자용 GPU에서 end-to-end 추론을 2초 미만으로 줄입니다.

## 사전 준비

### 요구 사항

- model-compose가 PATH에서 실행 가능해야 합니다.
- CUDA GPU 사용을 강력히 권장합니다. 파이프라인은 인코더를 bfloat16으로, 메인 스택을 float32 / float16으로 실행합니다. CPU·MPS도 동작하지만 느립니다.
- `torch>=2.5`, `transformers>=4.56`, `diffusers>=0.40`, `safetensors`, `tensordict`, `plyfile`, `pillow`를 설치할 수 있는 파이썬 환경이 필요합니다 — 첫 실행 시 격리된 `.venv/idol`에 자동 설치됩니다.
- 기본 미러 인코더(`bschooled/...`, `unsloth/FLUX.2-dev`)를 유지하면 HuggingFace 토큰이 **필요 없습니다**. 게이트 업스트림(`facebook/...`, `black-forest-labs/FLUX.2-dev`)으로 되돌리려면 두 리포지터리에 접근 가능한 HF 토큰이 필요합니다.

### 라이선스

Idol 코드는 **Apache 2.0 License**로 공개되어 있고, 모델 가중치는 speridlabs의 upstream 연구 라이선스를 따릅니다. 상업적 사용 전에 [upstream LICENSE](https://github.com/speridlabs/idol-sdk/blob/main/LICENSE)를 확인하세요.

### 가우시안 스플랫을 쓰는 이유

메시 기반 image-to-3D 출력과 비교:

- **빠른 브라우저 렌더링**: 순수 점 구름 래스터화 — 삼각형 세팅, UV 베이킹, PBR 셰이딩 파이프라인 불필요.
- **높은 시각 충실도**: 메시가 다루기 어려운 부드러운 실루엣, 머리카락, 식물, 반투명 표면을 잘 포착합니다.
- **메시 대체 아님**: 게임 엔진, DCC, 물리 파이프라인은 여전히 메시를 요구합니다. 웹 뷰어·AR/VR·시각화에는 Idol을, GLB가 필요하면 Pixal3D·AniGen·Hi3D를 사용하세요.

### 환경 설정

1. 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/image-to-3d/idol
   ```

2. (선택) HuggingFace 요청 수 제한에 걸리면 `HF_TOKEN`을 설정하세요:
   ```bash
   export HF_TOKEN=hf_xxx
   ```

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 첫 실행 시 `.venv/idol` 생성, 최소 의존성 설치, idol-sdk 클론, 메인 모델 가중치 약 3 GB, DINOv3 ViT-H+ 약 1.7 GB, FLUX.2 VAE 서브폴더 약 165 MB를 다운로드합니다. 컨트롤러 준비 완료까지 수 분이 걸립니다. 이후 실행은 캐시된 venv와 아티팩트를 재사용합니다.

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 최소 호출 — 기본 설정으로 .ply 스플랫 생성
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/subject.webp" \
     -F 'input={"image": "@img"}' \
     -o output.ply

   # 시드 고정으로 재현 가능한 샘플링
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/subject.webp" \
     -F 'input={"image": "@img", "seed": 42}' \
     -o output.ply

   # 사진 입력 — 넓은 "real" 크롭 사용
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img", "mode": "real"}' \
     -o output.ply

   # 머리카락·식물 등 세밀한 피사체용 조밀 출력
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/subject.webp" \
     -F 'input={"image": "@img", "num_gaussians": 1048576}' \
     -o output.ply
   ```

   **Web UI 사용:**
   - Web UI 접속: http://localhost:8081
   - `image` 업로드(배경은 임의 — BiRefNet이 제거함)
   - 선택적으로 `mode`(`synthetic` / `real`), `seed`, `num_gaussians` 설정
   - "Run Workflow" 클릭 시 스플랫 파일을 받습니다

3. **결과 확인**: `.ply` 파일을 [SparkJS](https://sparkjs.dev) 또는 [SuperSplat](https://superspl.at/editor)에 드래그하거나, Three.js 씬에서 `@mkkellogg/gaussian-splats-3d`로 로드하세요.

## 설정 레퍼런스

### 컴포넌트 필드

| 필드             | 설명                                                                                                                                              | 기본값               |
|------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|----------------------|
| `task`           | `image-to-3d`로 고정.                                                                                                                             | —                    |
| `driver`         | `custom`으로 고정.                                                                                                                                | —                    |
| `family`         | `idol`로 고정.                                                                                                                                    | —                    |
| `model`          | Idol 모델 저장소(HuggingFace repo 또는 로컬 경로).                                                                                                | `speridlabs/idol`    |
| `device`         | 컴퓨트 디바이스. `cuda` 권장. `fast` 비활성화 시 `mps` / `cpu`도 동작.                                                                            | `auto`               |
| `image_encoder`  | 이미지 조건화 인코더(현재 DINOv3 ViT-H+/16) 오버라이드. 표준 서브모듈 설정 — 인코더 dtype은 `precision`(`bfloat16` / `float16` / `float32`)으로 지정.| upstream (게이트)    |
| `vae`            | 잠재 VAE(현재 FLUX.2 VAE) 오버라이드. 표준 서브모듈 설정.                                                                                         | upstream (게이트)    |
| `optimize`       | CUDA 전용 샘플링 최적화(torch.compile, 배치 CFG, TF32, cuDNN SDPA).                                                                               | `true`               |
| `fast`           | fused CUDA fast 샘플러 사용. `kernels==0.19.0`과 Ampere+(sm_80+) 필요.                                                                            | `false`              |

### 액션 필드

| 필드                   | 설명                                                                                     | 기본값       |
|------------------------|------------------------------------------------------------------------------------------|--------------|
| `image`                | 입력 이미지(단일, 리스트, 또는 스트림).                                                  | —            |
| `seed`                 | 재현 가능한 샘플링을 위한 랜덤 시드.                                                     | `42`         |
| `batch_size`           | 입력이 리스트·스트림일 때 배치당 처리할 아이템 수.                                       | `1`          |
| `params.mode`          | 입력 종류: `synthetic`(크롭 1.2) 또는 `real`(크롭 1.7).                                  | `synthetic`  |
| `params.steps`         | flow-matching 샘플러 스텝 수.                                                            | `50`         |
| `params.cfg_strength`  | classifier-free guidance 강도. `<= 1.0`은 CFG 비활성화.                                  | `3.0`        |
| `params.rescale_t`     | flow-matching 타임스텝 스케줄 shift. `1.0`은 균일, 높을수록 초반 가중.                   | `3.0`        |
| `params.num_gaussians` | 목표 가우시안 수. `[32768, 1048576]` 범위, 32의 배수로 내림.                             | `262144`     |
| `params.crop_margin`   | 전처리된 피사체 주변 크롭 여백 override. `mode` 기본값을 덮어씁니다.                     | (mode 기반)  |

## 참고 사항

- **두 개의 게이트 인코더**: Idol은 기본적으로 `facebook/dinov3-vith16plus-pretrain-lvd1689m`(이미지 인코더)과 `black-forest-labs/FLUX.2-dev`(VAE)에 의존합니다. 둘 다 Hugging Face에서 약관 수락 후에만 다운로드할 수 있습니다. 번들된 설정은 역할 기반 `image_encoder` / `vae` 필드를 통해 이들을 `bschooled/dinov3-vith16plus-pretrain-lvd1689m`과 `unsloth/FLUX.2-dev`로 교체합니다 — 둘 다 비게이트이고 인코더 가중치는 upstream과 byte-identical입니다.
- **FLUX.2 VAE 부분 다운로드**: `unsloth/FLUX.2-dev`는 VAE와 함께 320억 파라미터 전체 DiT도 포함합니다. `allow_patterns: ["vae/*"]` 필터가 다운로드를 약 165 MB로 유지합니다 — Idol이 실제로 필요한 건 FLUX.2 VAE 가중치뿐입니다.
- **GitHub pip 패키지**: idol-sdk는 설치 가능한 pip 패키지지만 PyPI에 배포되지 않았습니다. 드라이버가 첫 설정 시 `speridlabs/idol-sdk@main`에서 설치합니다.
- **격리 런타임**: 모델 워커가 `.venv/idol`에서 실행되므로 idol의 torch 빌드가 컨트롤러 site-packages와 충돌하지 않습니다.
- **디바이스 지원**: CUDA·MPS·CPU 모두 기본 샘플링에서 동작합니다. MPS·CPU는 `optimize`를 무시합니다(torch.compile / TF32 없음). `fast` 샘플러는 CUDA Ampere+ 전용 — `cuda`가 아닌 디바이스로 해석되면 로드 시 에러를 던집니다.
- **가우시안 수 granularity**: `num_gaussians`는 32의 가장 가까운 배수(앵커 포인트 세분화)로 내림됩니다. Idol이 실제 사용된 값을 출력합니다.
- **출력**: 입력당 `.ply` 파일 하나(배치 입력이면 리스트). `.splat`은 지원하지 않으므로 필요 시 SuperSplat으로 변환하세요.
