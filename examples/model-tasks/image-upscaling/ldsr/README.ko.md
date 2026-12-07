# LDSR 이미지 Upscaling Model Task 예제

이 예제는 model-compose에서 LDSR(Latent Diffusion Super-Resolution) family로 디퓨전 기반 이미지 업스케일링을 수행하는 방법을 보여줍니다. 단일 패스 업스케일러와 달리 LDSR은 latent 공간에서 denoising diffusion 프로세스를 실행합니다.

## 개요

LDSR은 latent diffusion 논문(Rombach et al., 2022)에서 나왔으며 HuggingFace `diffusers` 라이브러리의 `LDMSuperResolutionPipeline`으로 배포되는 super-resolution variant입니다. 이 폴더의 형제들과 비교:

1. **GAN/transformer 업스케일러보다 풍부한 텍스처** — 환각이나 번짐 대신 자연스럽게 나타나는 세부
2. **확률적** — seed가 다르면 다른 출력 생성
3. **느림** — 이미지당 수십 스텝의 샘플링; GPU에서 초 단위, CPU에서 분 단위 예상
4. **4x 고정** — 공개된 OpenImages 체크포인트는 4x이며 현재 다른 스케일은 공개되지 않음

지연이 중요하면 `real-esrgan` 또는 `swinir`를 선택하세요. 속도보다 품질이 중요하면 LDSR을 선택하세요.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- torch, diffusers, PIL이 포함된 Python 환경 (자동 관리)
- 첫 실행 시 인터넷 접근 (모델 다운로드, ~2 GB)
- CUDA GPU 권장; CPU에서도 동작하지만 이미지당 몇 분 소요

### 모델 가중치

| 파일                                         | 크기   | 출처                                      |
|----------------------------------------------|--------|-------------------------------------------|
| `CompVis/ldm-super-resolution-4x-openimages` | ~2 GB  | HuggingFace에서 자동 다운로드             |

체크포인트는 표준 HuggingFace 캐시 디렉토리에 저장됩니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 기본값 (100 스텝)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg"

   # 적은 스텝 (더 빠름, 품질 약간 저하)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg" \
     -F "input={\"inference_steps\": 50}"
   ```

   **Web UI 사용:** http://localhost:8081 열기, 이미지 업로드, 필요시 `inference_steps`와 `seed` 조정, "Run Workflow" 클릭.

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/low-resolution-image.jpg", "inference_steps": 50}'
   ```

## 컴포넌트 상세

- **아키텍처**: Latent diffusion U-Net + VAE decoder (`diffusers.LDMSuperResolutionPipeline`)
- **스케일**: 4x (공개 체크포인트로 고정)
- **입력**: GPU가 수용할 수 있는 임의 해상도의 RGB 이미지; 출력 = `4 * input`
- **결정론성**: 재현성을 위해 `seed` 설정; 매 호출마다 새 샘플을 원하면 생략

## 커스터마이징

### 빠른 반복을 위해 스텝 감소

LDSR은 최종 실행에서 ~100 스텝으로 이점이 있지만 25-50 스텝이면 미리보기에 충분합니다:

```yaml
action:
  image: ${input.image as image}
  params:
    inference_steps: 25
```

### 확률적 샘플링

DDIM `eta`는 주입되는 노이즈 양을 제어합니다; 0.0은 결정론적, 1.0은 완전 확률적입니다. 중간 값은 부드러운 스타일 변동을 제공합니다:

```yaml
action:
  image: ${input.image as image}
  params:
    eta: 0.3
```

### 먼저 다운샘플

`downsample_method` 파라미터로 업스케일 전에 입력을 미리 축소할 수 있습니다 — 입력이 이미 모델의 유효 receptive field보다 클 때 유용합니다:

```yaml
action:
  image: ${input.image as image}
  params:
    downsample_method: bicubic
```

## 문제 해결

1. **첫 실행이 매우 느리거나 멈춘 것처럼 보임**: 체크포인트는 ~2 GB이며 첫 사용 시 다운로드됩니다. 이후 실행은 로컬 HuggingFace 캐시에서 로드됩니다.
2. **GPU 메모리 부족**: 입력 해상도를 낮추거나(LDSR의 VAE는 이에 따라 2차적으로 커짐) `inference_steps`를 줄여 피크 버퍼를 축소
3. **동일 입력에도 매 실행마다 출력이 다름**: 재현성을 위해 `seed`를 고정 정수로 설정
4. **CPU 실행이 참기 힘들게 느림**: `real-esrgan` 또는 `swinir`로 전환 — LDSR의 디퓨전 루프는 썸네일 이상의 작업에 CPU 상에서 실용적이지 않음
