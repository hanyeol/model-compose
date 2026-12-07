# HI-Diff 이미지 디블러링 모델 Task 예제

이 예제는 HI-Diff 확산 기반 복원 모델을 model-compose의 내장 `image-deblurring` task로 사용하여, 손떨림과 모션 블러가 있는 사진을 오프라인으로 복원하는 방법을 보여줍니다.

## 개요

1. **잠재 확산 복원**: 작은 Restormer 백본을 짧은 DDPM 샘플링(RealBlur 16 스텝, GoPro 8 스텝)으로 생성된 사전(prior)에 조건부로 실행
2. **완전 오프라인**: 가중치가 첫 실행 시 저자들의 Google Drive 아카이브에서 자동 다운로드됨
3. **원본 해상도 타일 처리**: 큰 이미지는 겹치는 타일로 분할해 CPU에서 블렌딩하여 VRAM 압박 없이 처리
4. **선택적 augmented inference** (일명 TTA): 8방향 D4 증강으로 품질 향상 (약 8배 느려짐)

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- 최소 8 GB RAM (GPU 권장; CPU도 동작하지만 매우 느림)
- 첫 실행 시 인터넷 연결 필요 (variant당 약 90-105 MB)

### Variant

| Variant | 학습 데이터 | 권장 용도 |
| --- | --- | --- |
| `RealBlur_J` | JPEG 실사진 | 일반 핸드헬드 사진 — 안전한 기본값 |
| `RealBlur_R` | RAW 체크포인트 variant | `RealBlur_J`가 디테일을 뭉갤 때 시도 |
| `GoPro` | GoPro 합성 모션 블러 | 액션/스포츠/빠른 피사체 |

`variant:`를 편집하고 해당 아카이브 URL로 교체하세요:

- `RealBlur_J`: `https://drive.usercontent.google.com/download?id=1zdAOurzjAONRmLuPmSi0nppyqT2ORIRg&export=download&confirm=t`
- `RealBlur_R`: `https://drive.usercontent.google.com/download?id=1inQwZ6SJIHYyZoQo702Mv4upjvgg3kFA&export=download&confirm=t`
- `GoPro`: `https://drive.usercontent.google.com/download?id=1cx0vCV5Z5fklnbqonZQad37vt4armEbT&export=download&confirm=t`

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
| `seed` | int | `100` | 확산 사전의 랜덤 시드 |

## 문제 해결

- **가중치 누락**: 드라이버는 `path` 디렉토리에 `net_g.pth`, `net_le_dm.pth`, `net_d.pth`가 있을 것으로 기대합니다. 디렉토리를 삭제하고 재실행하세요.
- **메모리 부족**: `tile_size`를 `512`, `tile_overlap`을 `64`로 낮추세요.
- **비정상 출력(NaN)**: 더 작은 타일을 사용하세요. 모델은 fp16에서 불안정하므로 드라이버가 fp32로 강제 실행합니다.

## 크레딧

- [HI-Diff](https://github.com/zhengchen1999/HI-Diff) — Zheng Chen et al., NeurIPS 2023 (Apache-2.0).
- ComfyUI-PhotoDeblur 포팅본을 기반으로 한 inference-only 벤더 포크.
