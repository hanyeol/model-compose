# Pose Detection Model Task 예제

이 예제는 model-compose의 내장 `pose-detection` 작업과 Ultralytics YOLO 포즈 모델을 사용하여 이미지에서 신체 키포인트를 검출하는 방법을 보여줍니다. 보편적인 COCO 17점 규격으로 다중 인물 자세를 빠르게 분석합니다.

## 개요

이 워크플로우는 다음과 같은 로컬 자세 검출을 제공합니다:

1. **로컬 자세 모델**: 외부 API 없이 Ultralytics YOLO 포즈 체크포인트를 로컬에서 실행
2. **COCO 17점 키포인트**: 사람마다 코, 눈, 귀, 어깨, 팔꿈치, 손목, 엉덩이, 무릎, 발목 반환
3. **다중 인물 검출**: 한 프레임에 여러 사람이 있는 장면에 최적화
4. **바운딩 박스와 점수**: 포즈마다 모델이 제공하는 바운딩 박스와 검출 점수 반환
5. **선택적 스켈레톤 이미지**: 자연스러운 17점 레이아웃 또는 OpenPose BODY_18(ControlNet 바로 사용) 스켈레톤 이미지 렌더링 가능
6. **자동 모델 관리**: 첫 실행 시 `yolo11n-pose.pt`를 자동 다운로드해 `~/.cache/mindor/models/ultralytics/`에 캐시

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- Ultralytics / PyTorch 실행을 위한 충분한 시스템 리소스 (권장: 4GB+ RAM)
- `ultralytics`, `torch`, `Pillow`가 설치된 Python 환경 (첫 실행 시 자동 설치)

### 모델 설정

`yolo11n-pose.pt` 체크포인트는 첫 실행 시 Ultralytics v8.3.0 릴리스 자산에서 자동 다운로드되어 `~/.cache/mindor/models/ultralytics/`에 캐시됩니다. 수동 설정은 필요 없습니다.

다른 체크포인트를 사용하려면 `model.path` / `model.url`을 다른 YOLO 포즈 가중치로 바꾸세요(아래 "다른 체크포인트 선택" 참고).

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 기본 다중 인물 자세 검출
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "max_detection_count": 5}'

   # OpenPose 스타일 스켈레톤 이미지 렌더링
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "return_skeleton_image": true, "skeleton_format": "openpose"}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 파일 업로드
   - 필요 시 `max_detection_count`, `min_confidence` 조정 및 `return_skeleton_image` / `skeleton_format` 토글
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "max_detection_count": 5}'
   ```

## 컴포넌트 상세

### 자세 검출 모델 컴포넌트
- **타입**: `pose-detection` 작업의 Model 컴포넌트
- **패밀리**: `yolo`
- **모델**: `yolo11n-pose.pt` (첫 실행 시 자동 다운로드)
- **특징**:
  - 밀집 장면에 최적화된 다중 인물 검출
  - 포즈당 17 COCO 키포인트
  - 모델이 제공하는 바운딩 박스와 검출 점수
  - 선택적 스켈레톤 이미지 렌더링 (17점 자연 레이아웃 또는 OpenPose BODY_18)
  - GPU 메모리 제한을 위한 직렬 실행(`max_concurrent_count: 1`)

### 모델 정보: YOLO11-Pose (Ultralytics)
- **개발자**: Ultralytics
- **형식**: 단일 스테이지 다중 인물 자세 검출
- **키포인트**: 17 COCO (코, 눈, 귀, 어깨, 팔꿈치, 손목, 엉덩이, 무릎, 발목)
- **3D/세그멘테이션 미지원**: YOLO 포즈는 2D 키포인트와 바운딩 박스만 제공
- **라이선스**: AGPL-3.0 (Ultralytics의 상업용 라이선스 별도)

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|----------|------|------|--------|------|
| `image` | image | 예 | - | 입력 이미지 파일 (JPEG, PNG 등) |
| `max_detection_count` | int | 아니오 | 5 | 이미지당 검출할 최대 자세 수 |
| `min_confidence` | float | 아니오 | 0.5 | 최소 자세 검출 신뢰도 (0.0 - 1.0) |
| `return_skeleton_image` | bool | 아니오 | false | 자세별 스켈레톤 이미지를 검은 캔버스 위에 렌더링 |
| `skeleton_format` | string | 아니오 | `natural` | 스켈레톤 레이아웃: `natural`(17점) 또는 `openpose`(BODY_18, ControlNet용) |

참고: `return_keypoints_3d`와 `return_segmentation_mask`는 YOLO 패밀리에서 지원되지 않습니다.

#### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `result.poses` | array | 검출된 자세들. 포즈마다 `bounding_box`, `score`, 기본적으로 `keypoints` 포함, 요청 시 `skeleton_image` 포함 |
| `result.width` | int | 분석 이미지 너비 (픽셀) |
| `result.height` | int | 분석 이미지 높이 (픽셀) |

각 포즈 엔트리:
- `bounding_box`: 픽셀 좌표의 `{x, y, width, height}` (검출기 제공)
- `score`: 검출 신뢰도
- `keypoints`: 17개 항목 — `x`, `y`(픽셀), `visibility`
- `skeleton_image` *(선택)*: 검은 캔버스 위의 PNG 인코딩 스켈레톤 (레이아웃은 `skeleton_format`에 따름)

## 문제 해결

### 자주 발생하는 문제

1. **모델 다운로드 실패**: `github.com/ultralytics/assets/releases`에 접근 가능한지 확인
2. **`ultralytics` import 오류**: `model-compose up`을 다시 실행해 셋업 요구사항 설치
3. **자세가 검출되지 않음**: `min_confidence`를 낮추거나 프레임에 사람이 보이는지 확인
4. **작은 사람의 정확도 저하**: 더 큰 변형으로 교체 — `yolo11s-pose.pt`, `yolo11m-pose.pt`, `yolo11x-pose.pt`

### 성능 최적화

- **모델 선택**: 속도는 `yolo11n-pose`, 정확도는 `yolo11x-pose`
- **이미지 전처리**: Ultralytics가 자동 리사이즈하므로 수동 축소 불필요
- **GPU**: 큰 속도 향상을 위해 CUDA 지원 `torch` 설치

## 커스터마이징

### 다른 체크포인트 선택

`model.path` / `model.url`을 원하는 Ultralytics YOLO 포즈 가중치로 지정:

```yaml
component:
  model:
    provider: local
    path: yolo11x-pose.pt
    url: https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11x-pose.pt
```

사용 가능한 크기 (정확도 ↑, 속도 ↓): `yolo11n-pose`, `yolo11s-pose`, `yolo11m-pose`, `yolo11l-pose`, `yolo11x-pose`. 구형 `yolov8*-pose` 계열도 동작합니다.

### YOLO vs BlazePose 선택

- 한 프레임에 **여러 사람**이 있는 경우 — YOLO는 다중 인스턴스 검출에 최적화
- 다운스트림 모델에 흔한 **COCO 17점** 규격 선호
- 3D 키포인트나 세그멘테이션 마스크가 필요 없음

단일 인물 33점 BlazePose(선택적 3D 키포인트 및 세그멘테이션 마스크 포함)는 `pose-detection/mediapipe` 예제를 참고하세요.

## 관련 예제

- `pose-detection/mediapipe`: 33점 랜드마크와 선택적 3D/세그멘테이션을 제공하는 MediaPipe BlazePose
- `object-detection/yolo`: 동일 Ultralytics 백본의 범용 객체 검출
