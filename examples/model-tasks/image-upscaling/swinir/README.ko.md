# SwinIR 이미지 Upscaling Model Task 예제

이 예제는 model-compose에서 SwinIR(Swin Transformer for Image Restoration) family로 이미지 복원을 수행하는 방법을 보여줍니다. 동일한 백본이 super-resolution, 노이즈 제거, JPEG 아티팩트 제거를 모두 처리하며 — 원하는 태스크는 요청 단위로 선택합니다.

## 개요

SwinIR (Liang et al., ICCVW 2021)은 픽셀 레벨 복원에 적용된 Swin Transformer입니다. RRDB 기반 업스케일러(`esrgan`, `real-esrgan`)와 비교:

1. **윈도우 기반 attention** — 로컬 컨볼루션 컨텍스트만이 아닌 장거리 의존성 포착
2. **멀티태스크 백본** — 하나의 아키텍처, `real_sr`, `classical_sr`, `dn`(노이즈 제거), `jpeg_car`(JPEG 아티팩트 제거)용 학습 체크포인트
3. **얇은 구조에 강함** — 텍스트, 머리카락, 격자 등 GAN 기반 업스케일러가 환각을 만들 수 있는 요소

노이즈 많은 실세계 입력의 GAN 샤프한 결과가 필요하면 Real-ESRGAN이 보통 더 또렷해 보입니다; 환각을 줄이고 싶을 때는 SwinIR이 적합합니다.

## 준비사항

### 체크포인트는 번들되지 않음

이 family는 기본 체크포인트를 자동 다운로드하지 **않습니다**. 원하는 태스크 + 스케일에 맞는 공식 릴리스 파일을 선택하세요:

- 릴리스: https://github.com/JingyunLiang/SwinIR/releases
- 실세계 x4: `003_realSR_BSRGAN_DFO_s64w8_SwinIR-L_x4_GAN.pth`
- 고전 x2: `001_classicalSR_DF2K_s64w8_SwinIR-M_x2.pth`
- 그레이스케일 노이즈 제거 (sigma 25): `005_colorDN_DFWB_s128w8_SwinIR-M_noise25.pth`

파일명이 설정을 인코딩합니다 — `_s64w8_`는 64 픽셀 학습 patch와 window-size 8을 의미합니다. YAML의 `window_size`와 `scale`을 그 값에 맞추세요.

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

## 태스크 Variant

`action.params.task`로 모델이 하는 작업을 선택합니다 — 하나의 체크포인트가 여러 태스크를 커버하지는 않습니다:

| 태스크         | 기능                                 | 일반적인 `scale` |
|----------------|--------------------------------------|------------------|
| `real_sr`      | 실세계 super-resolution              | 2, 3, 4          |
| `classical_sr` | Bicubic degradation super-resolution | 2, 3, 4, 8       |
| `dn`           | 컬러/그레이스케일 노이즈 제거         | 1                |
| `jpeg_car`     | JPEG 압축 아티팩트 제거               | 1                |

`jpeg_car`를 사용할 때는 체크포인트가 학습된 품질 레벨(10, 20, 30, 40)에 맞춰 `params.jpeg_quality`도 설정하세요.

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
  model:
    provider: local
    path: ./001_classicalSR_DF2K_s64w8_SwinIR-M_x2.pth
  # scale은 action에 있음; 컴포넌트 `scale:` 필드는 필요 없음
action:
  image: ${input.image as image}
  params:
    task: classical_sr
    scale: 2
    window_size: 8
```

## 문제 해결

1. **로드 시 파일을 찾을 수 없음**: `model.path`가 `model-compose up`을 실행한 작업 디렉토리 기준으로 해석되는지 확인
2. **state_dict shape 불일치**: `window_size`, `scale`, 태스크 variant가 모두 체크포인트 파일명 태그와 일치해야 함
3. **큰 입력에서 메모리 부족**: `tile_size`를 낮추거나 입력을 먼저 다운샘플링
4. **출력이 흐릿해 보임**: 실세계 사진에서는 GAN 학습된 Real-ESRGAN이 보통 더 또렷함; SwinIR은 환각을 줄이는 쪽을 택함
