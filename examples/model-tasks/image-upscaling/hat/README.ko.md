# HAT Image Upscaling Model Task 예제

이 예제는 HAT(Hybrid Attention Transformer) ONNX super-resolution 모델을 model-compose의 내장 `image-upscaling` task로 사용하여, 완전 오프라인의 고품질 트랜스포머 기반 이미지 upscaling을 제공하는 방법을 보여줍니다.

## 개요

이 워크플로우는 다음과 같은 로컬 이미지 upscaling을 제공합니다:

1. **ONNX 하드웨어 가속**: `onnxruntime`을 통해 HAT 트랜스포머 모델을 실행하며 CoreML / CUDA / DirectML / CPU provider를 자동 선택
2. **트랜스포머 기반 Super-Resolution**: HAT는 CNN 기반 upscaler보다 attention 당 더 많은 픽셀을 활성화하여, 더 많은 계산 비용 대신 ESRGAN 계열보다 선명한 텍스처를 생성
3. **자동 모델 관리**: 첫 사용 시 ONNX 가중치를 자동 다운로드 및 캐싱
4. **외부 API 불필요**: 최초 다운로드 후 완전 오프라인 처리
5. **자동 타일링**: 드라이버가 ONNX export의 고정 입력 shape를 읽어 그 크기에 맞춰 타일링하므로, 어떤 입력 크기도 처리 가능

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- HAT 실행을 위한 충분한 시스템 리소스 (권장: 8GB+ RAM, GPU 선호하지만 CPU도 동작)
- 동작 가능한 `onnxruntime` 배포판 (첫 사용 시 자동 설치됨)

### ESRGAN 계열 대신 HAT를 선택하는 이유

HAT는 Real-ESRGAN보다 느리지만 일반적으로 자연 사진에서 더 정교한 텍스처 디테일과 더 적은 "그려진 듯한" 아티팩트를 생성합니다. 처리 속도보다 화질이 중요할 때 HAT를 선택하고, 속도가 필요하면 Real-ESRGAN을 선택하세요.

**HAT의 이점:**
- **텍스처 재현성**: Hybrid self-attention이 Real-ESRGAN이 지나치게 매끄럽게 만드는 고주파 디테일을 보존
- **GAN 아티팩트 감소**: 트랜스포머 attention이 텍스트, 라인 아트, 건축물 장면에서 더 깨끗한 엣지를 생성
- **콘텐츠 유형별 안정성**: 자연 사진, 스크린샷, 일러스트 모두 모델 교체 없이 좋은 결과를 얻음

**트레이드오프:**
- **느린 추론**: Attention이 Real-ESRGAN의 convolutional backbone보다 무거움
- **export별 고정 입력 shape**: ONNX 그래프의 입출력 크기가 고정 (예: Maho의 x4 export는 192×192 → 768×768), 큰 이미지는 자동 타일링됨
- **fp16 미지원**: fp16으로 실행하면 NaN 픽셀이 발생하며, fp32만 안전
- **더 높은 메모리 사용**: 타일당 메모리 사용량이 CNN 기반 upscaler보다 큼

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/image-upscaling/hat
   ```

2. 추가 환경 구성 불필요 - 모델 및 의존성 자동 관리

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/low-resolution-image.jpg"
   ```

   **웹 UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 입력 매개변수 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run image-upscaling-hat --input '{"image": "/path/to/your/low-resolution-image.jpg"}'
   ```

## 컴포넌트 세부사항

### HAT Upscaling Model 컴포넌트 (기본)
- **유형**: `image-upscaling` task, `custom` driver, `hat` family를 사용하는 Model 컴포넌트
- **목적**: 로컬 트랜스포머 기반 이미지 super-resolution
- **모델**: `MahoCommerce/Real_HAT_GAN_sharper-ONNX` (`onnx/model.onnx`, 약 161 MB)
- **아키텍처**: HAT (Hybrid Attention Transformer) — channel + window attention 하이브리드
- **기능**:
  - Scale과 tile size는 ONNX 그래프에서 자동으로 읽음; 수동 설정 불필요
  - 임의 입력 크기에 대해 padding을 적용한 자동 타일링
  - 자동 ONNX provider 선택 (Apple Silicon에서 CoreML, 그 외 CUDA / DirectML / CPU)
  - 자동 모델 다운로드 및 캐싱

### 모델 정보: HAT Sharper

- **개발자**: Xiangyu Chen, Xintao Wang, Jiantao Zhou, Yu Qiao, Chao Dong (XPixelGroup)
- **ONNX Export**: MahoCommerce — fp32, opset 17, 정적 1×3×192×192 입력 → 1×3×768×768 출력 (4배)
- **강점**: 텍스트, 라인 아트, 자연 텍스처; GAN upscaler가 뭉개는 디테일 보존
- **입출력**: RGB 이미지, 종횡비 유지
- **라이선스**: Apache 2.0 (모델 및 ONNX export)

## 워크플로우 세부사항

### "Upscale Image with HAT" 워크플로우 (기본)

**설명**: HAT super-resolution 트랜스포머를 사용하여 이미지 해상도를 향상시킵니다.

#### Job Flow

이 예제는 명시적인 job 없이 간소화된 단일 컴포넌트 구성을 사용합니다.

```mermaid
graph TD
    %% 기본 job (암묵적)
    J1((기본<br/>job))

    %% 컴포넌트
    C1[HAT Upscaling Model<br/>컴포넌트]

    %% Job-컴포넌트 연결
    J1 -.-> C1
    C1 -.-> |upscaled 이미지| J1

    %% 입출력
    Input((입력)) --> J1
    J1 --> Output((출력))
```

#### 입력 매개변수

| 매개변수 | 유형 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `image` | image | 예 | - | 업스케일할 입력 이미지 파일 (JPEG, PNG 등) |

#### 출력 형식

| 필드 | 유형 | 설명 |
|------|------|------|
| - | image | ONNX export의 네이티브 scale에 해당하는 업스케일된 이미지 (Maho export는 4배) |

## 시스템 요구사항

### 최소 요구사항
- **RAM**: 8GB (큰 입력은 16GB+ 권장)
- **VRAM**: 4GB GPU 메모리 (선택사항; CPU도 동작하지만 더 느림)
- **디스크 공간**: 모델 저장 및 캐시를 위한 2GB+
- **CPU**: 멀티코어 프로세서 (4+ 코어 권장)
- **인터넷**: 최초 모델 다운로드 시에만 필요

### 성능 참고사항
- 첫 실행 시 ONNX 가중치 다운로드 (~161 MB)
- 모델 로딩은 하드웨어에 따라 수 초 소요
- GPU / CoreML provider가 추론 속도를 크게 향상
- 처리 시간은 타일 수에 비례 (대략 입력 너비 × 높이 / tile_size²)
- 타일 크기는 ONNX export의 정적 입력 shape에 의해 결정됨

## 커스터마이징

### 타일 Padding

Padding을 크게 하면 타일 간 이음매 아티팩트가 줄지만 추론 호출 수가 증가합니다. 기본값(`tile_pad_size: 24`)은 HAT의 window size 16에 대한 안전한 균형점입니다.

```yaml
action:
  image: ${input.image as image}
  params:
    tile_pad_size: 32
```

### 다른 ONNX Export 사용하기

HAT를 직접 export(예: `Real_HAT_GAN_sharper.pth`로부터)했고 입력 차원이나 scale factor가 다르면, 결과 `.onnx`를 HuggingFace에 호스팅하거나 `provider: local`로 디스크상 파일을 지정하세요. 드라이버가 ONNX 그래프에서 타일 크기와 scale을 자동으로 읽습니다. fp32를 유지하세요 — HAT는 fp16에서 수치적으로 불안정합니다.

## 문제 해결

### 일반적인 문제

1. **NaN 출력 또는 검은 이미지**: HAT의 fp16 export를 실행 중입니다. 위의 fp32 export를 사용하세요.
2. **Shape 추론 실패**: ONNX export의 입출력이 정적 공간 차원을 가지는지 확인하세요 (dynamic axes가 열려 있으면 안 됨).
3. **메모리 부족**: `tile_pad_size`를 줄이거나 더 작은 입력을 처리하세요. 보통 GPU VRAM이 병목입니다.
4. **모델 다운로드 실패**: 인터넷 연결, 디스크 공간, HuggingFace 접근성을 확인하세요.
5. **느린 처리**: 하드웨어 가속 provider가 활성화되어 있는지 확인하세요. 런타임 로그가 모델 로드 시 선택된 provider를 출력합니다.

## API 기반 솔루션과의 비교

| 기능 | 로컬 HAT | 클라우드 향상 API |
|------|---------|-----------------|
| 프라이버시 | 완전한 프라이버시 | 이미지가 공급자로 전송됨 |
| 비용 | 하드웨어 비용만 | 이미지당 가격 |
| 지연시간 | 하드웨어 의존 | 네트워크 + 처리 지연시간 |
| 가용성 | 오프라인 가능 | 인터넷 필요 |
| 품질 제어 | 일관된 결과 | 가변 품질 |
| 배치 처리 | 무제한 | Rate limit 적용 |
| 커스터마이징 | 모델 선택, 매개변수 | 제한된 API 옵션 |
| 설정 복잡도 | 모델 다운로드 필요 | API 키만 필요 |
| 파일 크기 제한 | 하드웨어 제한 | API 제한 |

## 고급 사용법

### 한 워크플로우에서 HAT와 Real-ESRGAN 비교
```yaml
workflow:
  title: Side-by-side upscale
  jobs:
    - id: hat
      component: hat-upscaler
      input:
        image: ${input.image}
    - id: real-esrgan
      component: real-esrgan-upscaler
      input:
        image: ${input.image}
```

### 다단계 향상 파이프라인
```yaml
workflows:
  - id: photo-restoration
    jobs:
      - id: upscale
        component: hat-upscaler
        input:
          image: ${input.image}
      - id: denoise
        component: image-denoiser
        input:
          image: ${upscale.output}
```
