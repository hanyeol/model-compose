# BEN2 (ONNX) Image Background Removal 예제

이 예제는 BEN2 ONNX 배경 제거 모델을 model-compose 의 `image-background-removal` task `custom` 드라이버(`family: ben2`)로 사용하는 방법을 보여줍니다. 드라이버가 ONNX export 를 `onnxruntime` 으로 직접 로드하므로 torch wheel 이 필요 없습니다.

## 개요

1. **ONNX 하드웨어 가속**: `onnxruntime` 으로 BEN2 를 실행하며 CoreML / CUDA / DirectML / CPU provider 를 자동 선택
2. **torch 비의존**: `ben2` family 드라이버는 `onnxruntime` + `numpy` 만 설치
3. **입력 크기 + dtype 자동 탐지**: 드라이버가 ONNX 그래프의 고정 입력 shape 과 dtype 을 읽어옴. fp16(기본 onnx-community export) 과 fp32 사용자 export 모두 동작
4. **min/max alpha 재정규화**: BEN2 의 출력은 정규화되어 있지 않음. 드라이버가 각 이미지의 mask 를 min/max 로 리스케일하여 가장 어두운 픽셀 = 0, 가장 밝은 픽셀 = 1 로 맞춤
5. **외부 API 불필요**: 최초 모델 다운로드 후 완전 오프라인

## BEN2 vs BiRefNet 선택 기준

| 항목 | BEN2 | BiRefNet |
|---|---|---|
| 주 강점 | 인물, 사람, 일반 매팅 | Dichotomous salient-object 마스크 |
| 속도 | 빠름 (1024 fp16) | export 에 따라 다름 (512/1024/2048) |
| 머리카락/털 엣지 품질 | 양호 | 우수 (matting-grade 변형 존재) |
| Export 크기 | ~220 MB fp16 | ~115 MB fp16 / ~224 MB fp32 (Lite) |

사람/제품 사진에는 BEN2 를 먼저 시도하세요. 머리카락/털 경계가 더 섬세해야 하면 `family: birefnet` 으로 전환.

## 준비사항

### 필수 요구사항
- PATH 에 model-compose 가 설치되어 있어야 함
- BEN2 실행을 위한 충분한 RAM (8GB+ 권장)
- 플랫폼에 맞는 `onnxruntime` wheel (자동 관리됨)

### 환경 구성

예제 디렉토리로 이동:
```bash
cd examples/model-tasks/image-background-removal/ben2
```

추가 환경 구성 불필요 — 모델과 의존성은 최초 실행 시 자동 관리됩니다.

## 실행 방법

```bash
model-compose up
```

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "image=@/path/to/your/input-image.jpg" \
  -F "format=cutout"
```

Web UI: http://localhost:8081

## 컴포넌트 세부사항

- **유형**: `image-background-removal` task, `custom` driver, `ben2` family 를 사용하는 Model 컴포넌트
- **모델**: `onnx-community/BEN2-ONNX` (`onnx/model_fp16.onnx`, ~220 MB fp16)
- **베이스 모델**: `PramaLLC/BEN2` (Apache-2.0) — Background Erase Network 2
- **전처리**: ONNX 그래프의 고정 정사각형 입력 크기(이 export 는 1024×1024)로 LANCZOS resize, ImageNet mean/std 정규화
- **출력 형식**: `cutout` (RGBA 투명 배경) 또는 `mask` (단일 채널 그레이스케일)

## Apple Silicon

`device: auto` 이면 CoreML provider 가 자동 선택됩니다. fp16 export 가 CoreML 이슈를 일으키면 CPU 로 폴백:

```yaml
component:
  ...
  device: cpu
```

## 출력 형식

| 형식 | 동작 |
|---|---|
| `cutout` (기본) | 입력 RGB + 예측된 alpha matte 로 구성된 RGBA 이미지 |
| `mask` | alpha matte 의 단일 채널 그레이스케일 이미지, 입력 크기로 리사이즈됨 |
