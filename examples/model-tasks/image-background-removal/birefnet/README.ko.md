# BiRefNet (ONNX) Image Background Removal 예제

이 예제는 BiRefNet ONNX 배경 제거 모델을 model-compose 의 `image-background-removal` task `custom` 드라이버(`family: birefnet`)로 사용하는 방법을 보여줍니다. 드라이버가 ONNX export 를 `onnxruntime` 으로 직접 로드하므로 torch wheel 이 필요 없습니다.

## 개요

1. **ONNX 하드웨어 가속**: `onnxruntime` 으로 BiRefNet 을 실행하며 CoreML / CUDA / DirectML / CPU provider 를 자동 선택
2. **torch 비의존**: `birefnet` family 드라이버는 `onnxruntime` + `numpy` 만 설치. HuggingFace 드라이버가 끌어오는 PyTorch 스택 전체가 빠짐
3. **입력 크기 자동 탐지**: 드라이버가 ONNX 그래프의 고정 입력 shape 를 읽어옴(예: onnx-community Lite export 는 512×512). Lite 와 HR-matting export 를 같은 드라이버로 지원
4. **외부 API 불필요**: 최초 모델 다운로드 후 완전 오프라인
5. **표준 전처리**: ImageNet mean/std 정규화와 sigmoid 는 드라이버가 수행

## HuggingFace 드라이버와의 비교

| 항목 | `driver: custom, family: birefnet` (이 예제) | `driver: huggingface` |
|---|---|---|
| 런타임 | onnxruntime 만 | transformers + torch + torchvision |
| 설치 용량 | 작음 (~onnxruntime + numpy) | 큼 (~torch + transformers + timm + kornia) |
| 모델 소스 | 사전 빌드된 `.onnx` 파일 | HuggingFace 전체 스냅샷 (.safetensors + Python 코드) |
| 하드웨어 가속 | CoreML / CUDA / DirectML (onnxruntime EP) | CUDA / MPS / CPU (torch) |

PyTorch 없이 가벼운 서버 배포가 필요하면 `custom` family 를, 이미 torch 기반 스택이 구축되어 있으면 `huggingface` 를 선택하세요.

## 준비사항

### 필수 요구사항
- PATH 에 model-compose 가 설치되어 있어야 함
- BiRefNet 실행을 위한 충분한 RAM (8GB+ 권장)
- 플랫폼에 맞는 `onnxruntime` wheel (자동 관리됨)

### 환경 구성

예제 디렉토리로 이동:
```bash
cd examples/model-tasks/image-background-removal/birefnet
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

- **유형**: `image-background-removal` task, `custom` driver, `birefnet` family 를 사용하는 Model 컴포넌트
- **모델**: `onnx-community/BiRefNet_lite-ONNX` (`onnx/model.onnx` ~224 MB fp32 또는 `onnx/model_fp16.onnx` ~115 MB fp16)
- **베이스 모델**: `ZhengPeng7/BiRefNet_lite` (MIT) — Bilateral Reference U-Net
- **전처리**: ONNX 그래프의 고정 정사각형 입력 크기(이 export 는 512×512)로 BILINEAR resize, ImageNet mean/std 정규화
- **출력 형식**: `cutout` (RGBA 투명 배경) 또는 `mask` (단일 채널 그레이스케일)

### 모델 변형

| 변형 | 리포 / 파일 | 입력 크기 | 비고 |
|---|---|---|---|
| Lite | `onnx-community/BiRefNet_lite-ONNX` · `onnx/model.onnx` | 512×512 | Fast, fp32 |
| Lite fp16 | `onnx-community/BiRefNet_lite-ONNX` · `onnx/model_fp16.onnx` | 512×512 | 절반 크기 가중치; 일부 provider 에서 fp16 연산 |

정적 NCHW 입력 `[1, 3, H, H]` 를 가진 BiRefNet ONNX export 는 모두 동작합니다. 드라이버가 그래프에서 `H` 를 읽어옵니다.

## Apple Silicon

`device: auto` 이면 CoreML provider 가 자동 선택됩니다. 특정 BiRefNet export 가 CoreML 런타임 에러를 일으키면 CPU 로 명시적으로 폴백하세요:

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
