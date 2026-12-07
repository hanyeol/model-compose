# 얼굴 검출 모델 태스크 예제 (YOLO)

이 예제는 model-compose의 내장 `face-detection` 태스크와 YOLOv8 얼굴 검출기를 사용하여 이미지에서 얼굴을 검출하는 방법을 보여줍니다. 빠르고 가벼운 바운딩 박스 전용 얼굴 검출을 제공합니다.

## 개요

이 워크플로우는 다음과 같은 로컬 얼굴 검출 기능을 제공합니다:

1. **로컬 얼굴 검출 모델**: 외부 API 없이 YOLOv8 기반 얼굴 검출기(`Bingsu/adetailer` face_yolov8n)를 로컬에서 실행
2. **바운딩 박스만 제공**: 얼굴당 축 정렬 바운딩 박스와 검출 점수를 반환
3. **랜드마크/속성 미지원**: 이 패밀리는 얼굴 랜드마크, 성별, 나이를 제공하지 않습니다. 이러한 정보가 필요하면 `face-detection/insightface` 예제를 사용하세요
4. **경량·고속**: 순수 바운딩 박스 검출에서 InsightFace보다 모델 크기가 작고 CPU 비용이 낮음
5. **자동 모델 관리**: 첫 실행 시 체크포인트를 받아오고 이후에는 캐시된 복사본을 재사용

## 준비

### 사전 요구사항

- PATH에서 접근 가능한 model-compose 설치
- 검출기를 구동할 수 있는 충분한 시스템 리소스 (권장: RAM 2GB 이상)
- `ultralytics`, `opencv-python`을 포함한 Python 환경 (첫 실행 시 자동 설치)

### 모델 설정

기본 체크포인트 `Bingsu/adetailer/face_yolov8n.pt`는 첫 실행 시 Hugging Face Hub에서 자동으로 다운로드되어 표준 Hugging Face 캐시 디렉터리에 저장됩니다. 별도의 수동 설정은 필요하지 않습니다.

미리 다운로드한 체크포인트를 사용하려면 `model-compose.yml`의 `model:` 블록 주석을 해제하고 로컬 `.pt` 파일 경로를 `path`에 지정하세요.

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
     -F 'input={"image": "@image"}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - `image` 파일을 업로드하고 필요에 따라 `min_confidence` 또는 `max_detection_count`를 조정
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg"}'
   ```

## 컴포넌트 상세

### 얼굴 검출 모델 컴포넌트
- **타입**: `face-detection` 태스크를 사용하는 Model 컴포넌트
- **패밀리**: `yolo` (Ultralytics 백엔드)
- **모델**: `Bingsu/adetailer` face_yolov8n (첫 실행 시 자동 다운로드)
- **특징**:
  - YOLOv8 nano 얼굴 검출기 — 작고 빠르며 CPU 친화적
  - 얼굴별 신뢰도 점수를 포함한 바운딩 박스
  - 메모리 사용량을 제한하기 위해 순차 실행(`max_concurrent_count: 1`)
  - `return_landmarks: false`가 강제됩니다 — YOLO 얼굴 검출기는 랜드마크를 예측하지 않습니다

### 모델 정보: face_yolov8n (adetailer)
- **제공처**: Hugging Face Hub의 `Bingsu/adetailer`
- **검출기**: 얼굴 데이터로 학습된 YOLOv8 nano
- **랜드마크**: 미지원
- **라이선스**: Hugging Face Hub의 모델 카드를 참고하세요

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|----------|------|------|--------|------|
| `image` | image | 예 | - | 입력 이미지 파일 (JPEG, PNG 등) |
| `max_detection_count` | int | 아니오 | 0 | 반환할 최대 얼굴 수. 0이면 제한 없음 |
| `min_confidence` | float | 아니오 | 0.5 | 최소 검출 신뢰도 (0.0 - 1.0) |
| `crop_margin_ratio` | float | 아니오 | 0.0 | 반환되는 바운딩 박스에 추가할 여백 비율 (박스 크기 기준) |
| `detection_size` | int | 아니오 | 640 | 검출 전 긴 변 리사이즈 크기. 값이 클수록 작은 얼굴 재현율이 향상됨 |
| `iou_threshold` | float | 아니오 | 0.45 | NMS(비최대 억제)에 사용되는 IoU 임계값 |

#### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `faces` | array | 검출된 얼굴마다 `bounding_box`와 `score`를 담은 항목 |
| `width` | int | 분석된 이미지의 가로 픽셀 수 |
| `height` | int | 분석된 이미지의 세로 픽셀 수 |

## 문제 해결

### 자주 발생하는 문제

1. **얼굴이 검출되지 않음**: `min_confidence`를 낮추거나 `detection_size`를 늘리고, 피사체가 명확히 보이는지 확인하세요
2. **체크포인트를 찾을 수 없음**: 첫 실행에서 자동 다운로드됩니다. `huggingface.co` 접근 가능 여부를 확인하세요
3. **ultralytics 설치 실패**: 지원되는 Python 버전(3.8 이상)을 사용 중인지, `pip`이 최신인지 확인하세요
4. **같은 얼굴에 중복 박스가 표시됨**: `iou_threshold`를 낮춰 더 강한 NMS를 적용하세요

### 성능 최적화

- **GPU**: NVIDIA 하드웨어에서는 CUDA 지원 PyTorch 빌드를 설치하면 추론 속도가 빨라집니다
- **검출 크기**: 지연 시간을 줄이려면 `detection_size`를 낮추고(예: 416), 작은 얼굴 재현율을 높이려면 올리세요(예: 960)
- **동시 요청**: 메모리가 허용하는 경우에만 `max_concurrent_count`를 증가시키세요

## 관련 예제

- `face-detection/insightface`: 5점 랜드마크와 선택적 성별/나이를 제공하는 더 풍부한 검출기
- `face-detection/mediapipe`: 6점 키포인트를 제공하는 경량 온디바이스 검출기
