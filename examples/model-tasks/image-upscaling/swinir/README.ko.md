# SwinIR 이미지 Upscaling Model Task 예제

이 예제는 model-compose에서 SwinIR(Swin Transformer for Image Restoration) family로 이미지 복원을 수행하는 방법을 보여줍니다. 동일한 백본이 super-resolution, 노이즈 제거, JPEG 아티팩트 제거를 모두 처리하며 — 원하는 태스크는 요청 단위로 선택합니다.

## 개요

SwinIR (Liang et al., ICCVW 2021)은 픽셀 레벨 복원에 적용된 Swin Transformer입니다. RRDB 기반 업스케일러(`esrgan`, `real-esrgan`)와 비교:

1. **윈도우 기반 attention** — 로컬 컨볼루션 컨텍스트만이 아닌 장거리 의존성 포착
2. **멀티태스크 백본** — 하나의 아키텍처, 실세계 SR, classical SR, 노이즈 제거, JPEG 아티팩트 제거용 학습 체크포인트
3. **얇은 구조에 강함** — 텍스트, 머리카락, 격자 등 GAN 기반 업스케일러가 환각을 만들 수 있는 요소

노이즈 많은 실세계 입력의 GAN 샤프한 결과가 필요하면 Real-ESRGAN이 보통 더 또렷해 보입니다; 환각을 줄이고 싶을 때는 SwinIR이 적합합니다.

## 준비사항

### 체크포인트는 번들되지 않음

이 family는 기본 체크포인트를 자동 다운로드하지 **않습니다**. 원하는 태스크 + 스케일에 맞는 공식 릴리스 파일을 선택하세요:

- 릴리스: https://github.com/JingyunLiang/SwinIR/releases
- 실세계 x4: `003_realSR_BSRGAN_DFO_s64w8_SwinIR-L_x4_GAN.pth`
- 고전 x2: `001_classicalSR_DF2K_s64w8_SwinIR-M_x2.pth`
- 그레이스케일 노이즈 제거 (sigma 25): `005_colorDN_DFWB_s128w8_SwinIR-M_noise25.pth`

파일명이 설정을 인코딩합니다 — `SwinIR-L`은 real-world large variant, `_x4_`는 upscale factor입니다. 컴포넌트의 `variant`와 `scale`을 거기 맞추세요.

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- torch, torchvision, basicsr, PIL이 포함된 Python 환경 (자동 관리)
- 다운로드된 SwinIR 체크포인트 (위 참조)

## 실행 방법

1. **체크포인트를 `model-compose.yml` 옆에 배치 (또는 `model.path`를 편집):**
   ```bash
   wget https://github.com/JingyunLiang/SwinIR/releases/download/v0.0/003_realSR_BSRGAN_DFO_s64w8_SwinIR-L_x4_GAN.pth
   ```

2. **서비스 시작:**
   ```bash
   model-compose up
   ```

3. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg"
   ```

   **Web UI 사용:** http://localhost:8081 열기, 이미지 업로드, "Run Workflow" 클릭.

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/low-resolution-image.jpg"}'
   ```

## Variant

컴포넌트의 `variant`로 아키텍처를 선택합니다 — 체크포인트와 일치하는 것을 고르세요:

| Variant            | 기능                                       | 일반적인 `scale` |
|--------------------|--------------------------------------------|------------------|
| `real-sr-medium`   | 실세계 super-resolution (SwinIR-M)         | 2, 3, 4          |
| `real-sr-large`    | 실세계 super-resolution (SwinIR-L)         | 4                |
| `classical-sr`     | Bicubic degradation super-resolution       | 2, 3, 4, 8       |
| `lightweight-sr`   | 작은 백본의 classical SR                   | 2, 3, 4          |
| `color-dn`         | 컬러 노이즈 제거                           | 1                |
| `gray-dn`          | 그레이스케일 노이즈 제거                   | 1                |
| `color-jpeg-car`   | 컬러 JPEG 압축 아티팩트 제거               | 1                |
| `jpeg-car`         | 그레이스케일 JPEG 압축 아티팩트 제거       | 1                |

## 커스터마이징

### 타일 기반 처리

고해상도 입력은 GPU 메모리를 소진합니다. `tile_size`를 낮추거나 `0`으로 설정해 전체 이미지를 처리하세요:

```yaml
action:
  image: ${input.image as image}
  params:
    tile_size: 256
    tile_overlap: 32
```

### 고전 x2 업스케일링

```yaml
component:
  variant: classical-sr
  scale: 2
  model:
    provider: local
    path: ./001_classicalSR_DF2K_s64w8_SwinIR-M_x2.pth
action:
  image: ${input.image as image}
```

## 문제 해결

1. **로드 시 파일을 찾을 수 없음**: `model.path`가 `model-compose up`을 실행한 작업 디렉토리 기준으로 해석되는지 확인
2. **state_dict shape 불일치**: `variant`와 `scale`이 체크포인트의 아키텍처 및 upscale factor와 일치해야 함
3. **큰 입력에서 메모리 부족**: `tile_size`를 낮추거나 입력을 먼저 다운샘플링
4. **출력이 흐릿해 보임**: 실세계 사진에서는 GAN 학습된 Real-ESRGAN이 보통 더 또렷함; SwinIR은 환각을 줄이는 쪽을 택함
