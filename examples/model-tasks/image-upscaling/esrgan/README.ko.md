# ESRGAN 이미지 Upscaling Model Task 예제

이 예제는 model-compose의 image-upscaling 태스크를 사용해 원조 ESRGAN(RRDB-Net) 모델로 이미지를 업스케일하는 방법을 보여줍니다. ESRGAN은 Real-ESRGAN의 전신이며 깨끗한 입력 소스에 가장 적합합니다.

## 개요

ESRGAN (Enhanced Super-Resolution GAN, Wang et al., ECCVW 2018)은 지금도 Real-ESRGAN의 아키텍처 기반인 RRDB(Residual-in-Residual Dense Block) 백본을 도입했습니다. 원 모델은 깨끗한 degradation 파이프라인으로 학습되어 다음에서 빛을 발합니다:

1. **깨끗한 스튜디오 사진** — 압축 아티팩트 없음
2. **렌더링된 프레임** — 게임 캡처, 3D 렌더, UI 스크린샷
3. **고비트레이트 비디오 스틸**

노이즈가 많거나 압축된 실세계 입력에는 `real-esrgan` 형제 예제를 사용하세요 — 동일한 RRDB 백본을 JPEG 아티팩트, 센서 노이즈, 블러를 포함한 합성 degradation으로 재학습한 버전입니다.

## 준비사항

### 체크포인트는 번들되지 않음

이 family는 기본 체크포인트를 자동 다운로드하지 **않습니다**. 원 저자가 배포하는 공식 ESRGAN 가중치:

- **파일**: `RRDB_ESRGAN_x4.pth`
- **출처**: https://github.com/xinntao/ESRGAN/releases
- **대안**: `RRDB_PSNR_x4.pth` — PSNR 지향 체크포인트, 더 부드럽지만 지각적 선명도는 낮음

파일을 이 디렉토리(또는 다른 경로)에 다운로드한 다음 둘 중 하나:

- `model.path`를 로컬 파일로 지정 (번들 YAML처럼), 또는
- HuggingFace 저장소에 호스팅한 뒤 `provider: huggingface` + `repository` + `filename`으로 전환

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- torch, torchvision, basicsr, PIL이 포함된 Python 환경 (자동 관리)
- 다운로드된 ESRGAN 체크포인트 (위 참조)

## 실행 방법

1. **체크포인트를 `model-compose.yml` 옆에 배치:**
   ```bash
   # 예: 원 릴리스 사용
   wget https://github.com/xinntao/ESRGAN/releases/download/v0.0/RRDB_ESRGAN_x4.pth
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

## 컴포넌트 상세

- **아키텍처**: RRDB-Net (23개의 residual-in-residual dense block, 64 base features)
- **스케일**: 4x (체크포인트와 일치해야 함 — x2, x8 variant는 `scale` 변경 필요)
- **입력/출력**: 임의 해상도의 RGB 이미지; 출력 크기 = `scale * input`

## 커스터마이징

### 타일 기반 처리

큰 입력은 GPU 메모리를 초과합니다. 타일링을 활성화해 피크 VRAM을 제한하세요:

```yaml
action:
  image: ${input.image as image}
  params:
    tile_size: 512       # 0 = 전체 이미지를 한 번에 처리
    tile_pad_size: 10    # 타일 경계를 가리기 위한 reflect padding
```

### 반정밀도

CUDA에서 GPU 메모리를 절반으로 줄이고 처리량을 거의 두 배로 늘리며 눈에 띄는 품질 손실은 거의 없습니다:

```yaml
action:
  image: ${input.image as image}
  params:
    half_precision: true
```

### 다른 스케일 factor

컴포넌트의 `scale` 필드를 체크포인트에 맞춰 2x 가중치를 사용:

```yaml
component:
  model:
    provider: local
    path: ./RRDB_ESRGAN_x2.pth
  scale: 2
```

`scale`과 체크포인트의 불일치는 로드 시점에 `state_dict` shape 오류로 실패합니다.

## 문제 해결

1. **로드 시 파일을 찾을 수 없음**: `model.path`가 `model-compose up`을 실행한 디렉토리를 기준으로 해석되는지 확인
2. **메모리 부족**: `tile_size`를 낮추거나 `half_precision`을 활성화하거나 입력을 먼저 다운샘플링
3. **state_dict shape 불일치**: `scale`이 체크포인트와 일치해야 함 (x2 vs x4 vs x8)
4. **압축된 JPEG이 업스케일 후 더 나빠짐**: `real-esrgan` 형제 예제로 전환 — ESRGAN은 Real-ESRGAN이 명시적으로 억제하도록 학습된 아티팩트를 증폭시킴
