# MISCFilter 이미지 디블러링 모델 Task 예제

이 예제는 MISCFilter 디블러링 네트워크를 model-compose의 내장 `image-deblurring` task로 사용하여, NVIDIA GPU에서 손떨림과 모션 블러가 있는 사진을 단일 패스로 빠르게 복원하는 방법을 보여줍니다.

## 개요

1. **단일 forward pass**: MISCFilter는 확산 샘플링이 없어 많은 장면에서 비슷한 품질로 HI-Diff보다 훨씬 빠름
2. **CUDA 전용 deformable 커널**: 벤더링된 CUDA C 커널이 CuPy RawKernel을 통해 실행됨 — CPU/MPS 대체 불가
3. **원본 해상도 타일 처리**: 큰 이미지는 겹치는 타일로 분할해 CPU에서 블렌딩
4. **선택적 augmented inference** (일명 TTA): 8방향 D4 증강 평균 (약 8배 느려짐)

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- **CUDA 12 드라이버가 설치된 NVIDIA GPU** — CPU, Apple Silicon, AMD GPU에서는 동작하지 않음
- CUDA 12용 CuPy (첫 실행 시 드라이버의 setup requirement로 자동 설치)
- 첫 실행 시 인터넷 연결 필요 (3개 variant가 한 아카이브에 번들, 약 180 MB)

### Variant

| Variant | 학습 데이터 | 권장 용도 |
| --- | --- | --- |
| `RealBlur_J` | JPEG 실사진 | 일반 핸드헬드 사진 — 안전한 기본값 |
| `RealBlur_R` | RAW 체크포인트 variant | `RealBlur_J`가 디테일을 뭉갤 때 시도 |
| `GoPro` | GoPro 합성 모션 블러 | 액션/스포츠/빠른 피사체 |

하나의 아카이브에 세 variant의 `.pth`가 모두 들어있으며, `variant:` 필드로 선택합니다.

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```
2. 워크플로우 호출:
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/blurry-photo.jpg"
   ```

## 파라미터

| 파라미터 | 타입 | 기본값 | 설명 |
| --- | --- | --- | --- |
| `image` | image | — | 입력 이미지 |
| `tile_size` | int | `768` | 타일 크기; `0`이면 전체 이미지 단일 패스 |
| `tile_overlap` | int | `96` | 인접 타일 간 겹침 (`tile_size`보다 작아야 함) |
| `blend` | enum | `linear` | 타일 간 블렌딩 윈도우 |
| `augmented_inference` | bool | `false` | 8방향 증강 평균 (일명 TTA, 약 8배 느려짐) |

## 문제 해결

- **CuPy ImportError**: `cupy-cuda12x`가 정상 설치되었는지 확인; 첫 실행 시 드라이버가 자동 설치합니다.
- **CUDA / NVRTC 오류**: CUDA Toolkit이 12.x인지, Windows의 경우 `CUDA_PATH`가 설치 경로를 가리키는지 확인.
- **가중치 누락**: 드라이버는 `path` 디렉토리에 `<variant>.pth`가 있을 것으로 기대합니다. 디렉토리를 삭제하고 재실행하세요.
- **메모리 부족**: `tile_size`를 `512`, `tile_overlap`을 `64`로 낮추세요.

## 크레딧

- [MISCFilter](https://github.com/ChengxuLiu/MISCFilter) — Chengxu Liu et al., CVPR 2024 (MIT).
- ComfyUI-PhotoDeblur 포팅본을 기반으로 한 inference-only 벤더 포크.
