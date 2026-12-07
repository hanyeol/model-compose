# Face Detection Model Task 예제

이 예제는 model-compose의 내장 `face-detection` 작업과 MediaPipe BlazeFace를 사용하여 이미지에서 얼굴을 검출하는 방법을 보여줍니다. 빠른 온디바이스 얼굴 검출과 선택적 6점 키포인트를 제공합니다.

## 개요

이 워크플로우는 다음과 같은 로컬 얼굴 검출을 제공합니다:

1. **로컬 얼굴 검출 모델**: Google MediaPipe BlazeFace(short-range)를 외부 API 없이 로컬에서 실행
2. **바운딩 박스**: 얼굴마다 축정렬 바운딩 박스와 검출 점수를 반환
3. **선택적 키포인트**: 요청 시 6점 얼굴 키포인트(눈, 코끝, 입, 귀의 이주) 반환
4. **빠른 온디바이스 추론**: CPU 최적화 — 범용 하드웨어에서 실시간 파이프라인에 적합
5. **자동 모델 관리**: 첫 실행 시 `blaze_face_short_range.tflite`를 자동 다운로드하여 캐시 재사용

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- MediaPipe 실행을 위한 충분한 시스템 리소스 (권장: 4GB+ RAM)
- `mediapipe`와 `Pillow`가 설치된 Python 환경 (첫 실행 시 자동 설치)

### 모델 설정

`blaze_face_short_range.tflite` 파일은 첫 실행 시 Google MediaPipe 모델 저장소에서 자동 다운로드되어 `~/.cache/mindor/models/mediapipe/`에 캐시됩니다. 수동 설정은 필요 없습니다.

미리 받은 사본을 쓰려면 `model-compose.yml`의 `model:` 블록 주석을 해제하고 `path`를 로컬 파일 경로로 지정하세요.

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
   - `image` 파일 업로드, 필요 시 `return_landmarks` 토글
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "return_landmarks": true}'
   ```

## 컴포넌트 상세

### 얼굴 검출 모델 컴포넌트
- **타입**: `face-detection` 작업의 Model 컴포넌트
- **패밀리**: `blazeface`
- **모델**: `blaze_face_short_range.tflite` (첫 실행 시 자동 다운로드)
- **특징**:
  - 카메라로부터 약 2 m 이내 얼굴에 최적화된 short-range BlazeFace 검출기
  - 얼굴당 선택적 6점 키포인트
  - 낮은 지연의 CPU 친화적 추론
  - 메모리 제한을 위한 직렬 실행(`max_concurrent_count: 1`)

### 모델 정보: BlazeFace short-range (MediaPipe)
- **개발자**: Google MediaPipe
- **형식**: 온디바이스 얼굴 검출
- **키포인트**: 6점 (오른쪽 눈, 왼쪽 눈, 코끝, 입, 오른쪽 이주, 왼쪽 이주)
- **라이선스**: Apache 2.0

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|----------|------|------|--------|------|
| `image` | image | 예 | - | 입력 이미지 파일 (JPEG, PNG 등) |
| `max_detection_count` | int | 아니오 | 0 | 반환할 얼굴 수 상한; 0이면 무제한 |
| `min_confidence` | float | 아니오 | 0.5 | 최소 검출 신뢰도 (0.0 - 1.0) |
| `crop_margin_ratio` | float | 아니오 | 0.0 | 반환된 바운딩 박스를 박스 크기 비율로 여유 확장 |
| `return_landmarks` | bool | 아니오 | false | 얼굴당 6점 키포인트 포함 여부 |

#### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `faces` | array | 검출된 얼굴마다 `bounding_box`, `score`, 선택적 `landmarks` 포함 |
| `width` | int | 분석 이미지 너비 (픽셀) |
| `height` | int | 분석 이미지 높이 (픽셀) |

## 문제 해결

### 자주 발생하는 문제

1. **얼굴이 검출되지 않음**: `min_confidence`를 낮출 것. short-range 검출기는 약 2 m 이내의 얼굴을 가정
2. **`mediapipe` import 오류**: Python 3.9+ 확인, `model-compose up`을 다시 실행해 셋업 요구사항 설치
3. **모델 다운로드 실패**: `storage.googleapis.com`에 접근 가능한지 확인
4. **작은 얼굴을 놓침**: BlazeFace short-range는 근거리 얼굴에 맞춰져 있음 — 먼 거리는 full-range 변형으로 전환

### 성능 최적화

- **CPU로 충분**: BlazeFace는 실시간 온디바이스 추론용으로 설계되어 GPU가 필요 없음
- **이미지 전처리**: 매우 큰 이미지는 미리 축소. 긴 변 ~640px 이상에서는 성능 이득이 거의 없음
- **동시 요청**: CPU 코어가 여유로우면 `max_concurrent_count`를 늘릴 것

## 커스터마이징

### Full-Range 검출기로 전환

약 2 m를 넘는 얼굴용 full-range 체크포인트 사용:

```yaml
component:
  model:
    provider: local
    url: https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_full_range/float16/1/blaze_face_full_range.tflite
```

## 관련 예제

- `face-detection/insightface`: 5점 랜드마크와 선택적 성별/나이가 포함된 무거운 검출기
- `hand-detection/blazehand`: 동일 런타임의 MediaPipe 핸드 랜드마커
- `pose-detection/mediapipe`: 동일 런타임의 MediaPipe BlazePose
