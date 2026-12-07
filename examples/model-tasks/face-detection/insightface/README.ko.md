# Face Detection Model Task 예제

이 예제는 model-compose의 내장 `face-detection` 작업과 InsightFace를 사용하여 이미지에서 얼굴을 검출하는 방법을 보여줍니다. 오프라인 얼굴 검출과 함께 선택적으로 5점 랜드마크 및 성별/나이 추정을 제공합니다.

## 개요

이 워크플로우는 다음과 같은 로컬 얼굴 검출을 제공합니다:

1. **로컬 얼굴 검출 모델**: 외부 API 없이 InsightFace `antelopev2` 모델 팩을 로컬에서 실행
2. **바운딩 박스**: 얼굴마다 축정렬 바운딩 박스와 검출 점수를 반환
3. **선택적 랜드마크**: 요청 시 눈/코/입 모서리의 5점 얼굴 랜드마크 반환
4. **선택적 성별/나이**: 요청 시 성별과 나이 추정값 반환 (모델 팩에 서브모델 포함)
5. **자동 모델 관리**: 첫 실행 시 `antelopev2` 팩을 자동 다운로드하여 캐시 재사용

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- onnxruntime 실행을 위한 충분한 시스템 리소스 (권장: 4GB+ RAM)
- `insightface`, `opencv-python`, `onnxruntime`가 설치된 Python 환경 (첫 실행 시 자동 설치)

### 모델 설정

`antelopev2` 팩은 첫 실행 시 InsightFace GitHub 릴리스에서 자동 다운로드되어 `~/.cache/mindor/models/insightface/antelopev2/`에 캐시됩니다. 팩 구성:

```
antelopev2/
├── 1k3d68.onnx
├── 2d106det.onnx
├── genderage.onnx
├── glintr100.onnx
└── scrfd_10g_bnkps.onnx
```

미리 받아 놓은 사본을 쓰려면 `model-compose.yml`의 `model:` 블록 주석을 해제하고 `path`를 로컬 디렉터리로 지정하세요.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "return_landmarks": true}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - `image` 파일을 업로드하고 필요에 따라 `return_landmarks` / `return_gender_age` 토글
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "return_landmarks": true}'
   ```

## 컴포넌트 상세

### 얼굴 검출 모델 컴포넌트
- **타입**: `face-detection` 작업의 Model 컴포넌트
- **패밀리**: `insightface`
- **모델**: `antelopev2` 팩 (첫 실행 시 자동 다운로드)
- **특징**:
  - 5점 랜드마크를 갖춘 SCRFD-10G 검출기
  - `genderage.onnx`를 통한 선택적 성별/나이 추정
  - onnxruntime을 통한 CPU/GPU 추론
  - 직렬 실행(`max_concurrent_count: 1`)으로 GPU 메모리 제한

### 모델 정보: antelopev2 (InsightFace)
- **제공자**: InsightFace
- **검출기**: SCRFD-10G (`scrfd_10g_bnkps.onnx`)
- **랜드마크**: 5점 (양쪽 눈, 코, 양쪽 입꼬리)
- **라이선스**: 비상업적 연구용

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|----------|------|------|--------|------|
| `image` | image | 예 | - | 입력 이미지 파일 (JPEG, PNG 등) |
| `max_detection_count` | int | 아니오 | 0 | 반환할 얼굴 수의 상한; 0이면 무제한 |
| `min_confidence` | float | 아니오 | 0.5 | 최소 검출 신뢰도 (0.0 - 1.0) |
| `crop_margin_ratio` | float | 아니오 | 0.0 | 반환된 바운딩 박스를 박스 크기 비율로 여유 확장 |
| `return_landmarks` | bool | 아니오 | false | 얼굴당 5점 랜드마크 포함 여부 |
| `return_gender_age` | bool | 아니오 | false | 얼굴당 성별(`"male"`/`"female"`)과 정수 나이 포함 여부 |

#### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `faces` | array | 검출된 얼굴마다 `bounding_box`, `score`, 선택적 `landmarks` / `gender` / `age` 포함 |
| `width` | int | 분석된 이미지의 너비 (픽셀) |
| `height` | int | 분석된 이미지의 높이 (픽셀) |

## 문제 해결

### 자주 발생하는 문제

1. **얼굴이 검출되지 않음**: `min_confidence`를 낮추거나 피사체가 또렷하게 보이는지 확인
2. **모델 파일을 찾지 못함**: 첫 실행에서 자동 다운로드됨 — `github.com/deepinsight/insightface/releases`에 접근 가능한지 확인
3. **onnxruntime 설치 실패**: 플랫폼에 따라 `onnxruntime-gpu` 또는 `onnxruntime-silicon`을 명시적으로 설치해야 할 수 있음
4. **첫 실행이 느림**: 모델 로딩에 몇 초 소요됨 — 이후 추론은 빨라집니다

### 성능 최적화

- **GPU**: 빠른 추론을 위해 `onnxruntime-gpu`(CUDA) 또는 `onnxruntime-silicon`(Apple) 설치
- **검출 크기**: `detection_size`를 크게 하면 작은 얼굴 재현율이 올라가지만 지연이 증가
- **동시 요청**: GPU 메모리가 허용하는 경우에만 `max_concurrent_count`를 늘릴 것

## 관련 예제

- `face-detection/mediapipe`: 6점 키포인트를 제공하는 경량 온디바이스 검출기
- `face-embedding/insightface`: 동일한 팩을 사용해 신원 임베딩 추출
- `face-tracking/insightface`: 영상 프레임에서 신원을 추적하고 클러스터링
