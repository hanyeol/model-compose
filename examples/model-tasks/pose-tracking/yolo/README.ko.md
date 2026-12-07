# Pose Tracking Model Task 예제

이 예제는 model-compose의 내장 `pose-tracking` 작업을 통해 YOLOv8-pose를 사용하여 비디오 프레임 전반에서 사람의 포즈를 추적하는 방법을 보여줍니다. 업로드한 비디오에서 일정한 간격으로 프레임을 샘플링하여 검출 + ByteTrack / BoT-SORT 트래커로 실행하고, 각 사람이 프레임 사이에서 안정적인 `track_id`를 유지하도록 그룹화합니다 — 각 세그먼트에서 가장 높은 점수의 프레임에서 선정된 대표 포즈와 타임코드 세그먼트가 담긴 인물별 세그먼트 리포트를 생성합니다.

## 개요

이 워크플로우는 로컬 포즈 추적을 제공합니다:

1. **로컬 포즈 추적 모델**: 외부 API 없이 Ultralytics YOLOv8-pose를 로컬에서 실행
2. **프레임 샘플링**: ffmpeg으로 사용자가 지정한 간격으로 입력 비디오에서 프레임 추출
3. **아이덴티티 추적**: YOLO 내장 트래커(ByteTrack 또는 BoT-SORT)를 사용하여 동일 인물이 프레임 사이에서 안정적인 `track_id`를 유지
4. **세그먼트**: 프레임별 타임스탬프를 인물별 `start_time / end_time / duration` 세그먼트로 병합 집계
5. **대표 포즈**: 각 세그먼트는 해당 세그먼트에서 가장 높은 점수의 프레임의 keypoint(선택적으로 스켈레톤 이미지도)를 포함
6. **자동 모델 관리**: 첫 실행 시 YOLOv8-pose 체크포인트를 `~/.cache/mindor/models/ultralytics`에 다운로드하여 이후 재사용

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- ffmpeg가 설치되어 PATH에서 사용 가능 (프레임 추출용)
- ultralytics 실행을 위한 충분한 시스템 리소스 (권장: 4GB+ RAM)
- `ultralytics`와 `lap`이 있는 Python 환경 (첫 실행 시 자동 설치)

### 추적에 YOLO를 쓰는 이유

얼굴 추적과 달리, 사람 포즈에는 기본적으로 아이덴티티 임베딩이 없습니다. 대신 이 작업은 YOLO의 내장 트래커(ByteTrack / BoT-SORT)에 의존하며, 이들은 움직임 + IoU로 프레임을 연관시킵니다. 이는 다음을 의미합니다:

- 사람이 프레임 간에 계속 보이는 동안에는 안정적인 아이덴티티가 잘 동작
- 긴 가림이나 사람이 프레임을 떠났다 다시 들어오면 일반적으로 새로운 `track_id`가 부여됨
- 긴 간격에 걸쳐 트랙을 이어붙이려면 자체 외형 모델로 후처리 필요

### 환경 구성

1. 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/pose-tracking/yolo
   ```

2. 별도 환경 구성은 필요 없습니다 — 모델과 의존성은 자동으로 관리됩니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "clip=@/path/to/video.mp4" \
     -F 'input={"video": "@clip", "frame_interval": 5, "sampled_frame_rate": 6.0}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - `video` 파일 업로드
   - 필요 시 `frame_interval` / `sampled_frame_rate` / `tracker` / `min_confidence` 조정
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"video": "/path/to/video.mp4", "frame_interval": 5, "sampled_frame_rate": 6.0}'
   ```

## 컴포넌트 상세

### Frame Extractor 컴포넌트
- **Type**: `video-frame-extractor`
- **Driver**: `ffmpeg`
- **목적**: 일정 간격으로 입력 비디오에서 프레임을 샘플링하여 tracker에 이미지 스트림으로 흘려보냄
- **주요 노브**: `frame_interval` (1 = 모든 프레임, 5 = 5번째 프레임마다 등)
- **스트리밍**: 활성화. extractor의 청크별 형태는 `{image, timestamp, number, ...}`이며, `output: ${result[].image}`로 각 청크를 `image`만으로 투영하여 downstream 소비자는 순수 이미지 스트림만 보게 됨. 프레임은 ffmpeg가 생성하는 대로 pose-tracking으로 흘러가므로 긴 영상도 전체가 버퍼링되지 않음.

### Pose Tracking Model 컴포넌트
- **Type**: `pose-tracking` 작업의 Model 컴포넌트
- **Family**: `yolo`
- **Model**: `yolov8n-pose.pt` (첫 실행 시 Ultralytics 릴리스에서 다운로드)
- **기능**:
  - 프레임별 포즈를 검출하고 각 검출에 ByteTrack / BoT-SORT를 통해 tracker id 부여
  - 동일 id의 검출을 트랙별 세그먼트(`start_time / end_time / duration`)로 H:MM:SS.mmm 타임코드 형식으로 집계
  - `skeleton_format`으로 선택할 수 있는 COCO 17-point(natural) 또는 OpenPose BODY_18(ControlNet-ready) 배치의 keypoint와 선택적 렌더링 스켈레톤 이미지를 생성
  - GPU 메모리 제한과 트래커 상태 일관성을 위한 직렬 실행 (`max_concurrent_count: 1`)

### 모델 정보: YOLOv8-pose (Ultralytics)
- **개발자**: Ultralytics
- **작업**: 다중 인물 포즈 추정
- **Keypoints**: 17 (COCO 배치)
- **Tracker**: ultralytics `.track()` API를 통한 ByteTrack(기본) 또는 BoT-SORT
- **라이선스**: AGPL-3.0

## 워크플로우 상세

### 기본 워크플로우

**설명**: 업로드한 비디오에서 프레임을 샘플링하고, 포즈 추적을 실행하여 인물별 세그먼트를 반환.

#### Job 흐름

```mermaid
graph TD
    Input((Input<br/>video)) --> J1

    %% Jobs
    J1((frames<br/>job)) --> C1[Frame Extractor<br/>ffmpeg]
    C1 -.-> |[{image, timestamp, ...}]| J1

    J1 --> J2((track<br/>job))
    J2 -.-> C2[Pose Tracker<br/>yolo]
    C2 -.-> |{tracks, frame_count}| J2

    J2 --> Output((Output<br/>report))
```

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `video` | video (file) | Yes | - | 입력 비디오 파일 |
| `frame_interval` | number | No | 5 | 추출 시 N번째 프레임마다 샘플링 |
| `sampled_frame_rate` | number | No | 6.0 | *샘플링된* 시퀀스의 초당 프레임 수. 프레임별 타임스탬프 도출에 사용. `source_fps / frame_interval`로 설정 |
| `tracker` | string | No | `bytetrack` | 내부 ultralytics 트래커: `bytetrack`(기본, 빠름) 또는 `botsort`(가림 처리에 약간 유리, 연산량 증가) |
| `min_confidence` | number | No | 0.4 | 최소 YOLO 검출 신뢰도(0.0 – 1.0). 이 점수 미만 검출은 트래커에 도달하지 않음 |
| `min_frame_count` | number | No | 3 | 이 값보다 적은 샘플 프레임에만 등장하는 트랙 폐기 |
| `merge_gap` | number | No | 1.0 | 이 값(초)보다 짧은 간격의 인접 세그먼트 병합 |
| `return_keypoints` | boolean | No | true | 세그먼트마다 대표 프레임의 keypoint 반환(`skeleton_format`에 따라 배치 결정) |
| `return_skeleton_image` | boolean | No | false | 각 세그먼트의 대표 프레임을 검은 캔버스 위에 스켈레톤 이미지로 렌더링 |
| `skeleton_format` | string | No | `natural` | keypoint와 스켈레톤 이미지가 공유하는 스켈레톤 토폴로지: `natural`(COCO 17-point) 또는 `openpose`(BODY_18, ControlNet-ready) |

참고: 트래커는 소스 fps가 아닌 *샘플링된* fps로 공급됩니다. 30 fps 소스에 `frame_interval=5`를 지정했다면 `sampled_frame_rate=6.0`을 사용하세요. 값이 틀려도 추적 자체는 깨지지 않지만 보고된 모든 타임스탬프가 비례적으로 어긋납니다.

#### 출력 형식

`report`는 다음을 가진 JSON 객체입니다:

| 필드 | 타입 | 설명 |
|------|------|------|
| `tracks` | array | 트래커가 부여한 아이덴티티당 한 항목. 아래 참조. |
| `frame_count` | integer | 분석된 샘플 프레임의 총 개수 |

각 `tracks[i]` 항목:

| 필드 | 타입 | 설명 |
|------|------|------|
| `track_id` | integer | 이 인물에 대해 트래커가 부여한 id. 단일 추적 실행 내에서 안정적이지만 실행 간에 이식되지는 않음. |
| `segments` | array | `{start_time, end_time, duration, score, bounding_box, ...}` 리스트. 아래 참조. |
| `frame_count` | integer | 이 트랙이 등장한 샘플 프레임 수 |
| `score` | number | 이 트랙의 모든 프레임에 걸친 최고 검출 신뢰도 |

각 `segments[j]` 항목:

| 필드 | 타입 | 설명 |
|------|------|------|
| `start_time` | string | `H:MM:SS.mmm` 타임코드 형식의 세그먼트 시작 |
| `end_time` | string | `H:MM:SS.mmm` 타임코드 형식의 세그먼트 끝 |
| `duration` | string | `H:MM:SS.mmm` 타임코드 형식의 `end_time - start_time` |
| `score` | number | 이 세그먼트의 대표 프레임(세그먼트 내 최고 점수 프레임)의 검출 신뢰도 |
| `bounding_box` | object | 대표 프레임에서의 `{x, y, width, height}`(픽셀 좌표) |
| `keypoints` | array | 대표 프레임의 keypoints `{x, y, visibility}`(`skeleton_format=natural`이면 17 COCO 점, `skeleton_format=openpose`이면 18 OpenPose BODY 점). `return_keypoints`가 활성화된 경우에만 존재 |
| `skeleton_image` | image | 검은 캔버스 위에 PNG 인코딩된 스켈레톤(`skeleton_format`에 따른 배치). `return_skeleton_image`가 활성화된 경우에만 존재 |

예시 (`return_keypoints: false`, `return_skeleton_image: false`):

```json
{
  "report": {
    "tracks": [
      {
        "track_id": 1,
        "segments": [
          { "start_time": "0:00:02.000", "end_time": "0:00:08.500", "duration": "0:00:06.500", "score": 0.92, "bounding_box": { "x": 240, "y": 90, "width": 180, "height": 460 } },
          { "start_time": "0:00:14.000", "end_time": "0:00:17.000", "duration": "0:00:03.000", "score": 0.87, "bounding_box": { "x": 210, "y": 80, "width": 200, "height": 470 } }
        ],
        "frame_count": 21,
        "score": 0.92
      }
    ],
    "frame_count": 40
  }
}
```

### ControlNet-Ready 스켈레톤 이미지 렌더링

세그먼트별 BODY_18 스켈레톤 이미지를 표준 OpenPose 팔레트로 그려서 받으려면 `return_skeleton_image: true`와 `skeleton_format: openpose`를 설정하세요. 평탄화된 `skeleton_images` 리스트를 downstream의 이미지 프로세서 / ControlNet 컴포넌트로 흘려보내면 검출을 다시 하지 않고도 세그먼트별 포즈 참조를 얻을 수 있습니다.

```bash
model-compose run --input '{
  "video": "/path/to/clip.mp4",
  "return_skeleton_image": true,
  "skeleton_format": "openpose"
}'
```

## 시스템 요구사항

### 최소 요구사항
- **RAM**: 4GB (권장 8GB+)
- **디스크 공간**: `yolov8n-pose.pt` 체크포인트 ~10MB (`s / m / l / x` 변형은 더 큼)
- **CPU**: 현대적인 x86_64 또는 ARM64 프로세서
- **인터넷**: 1회성 모델 다운로드에 필요

### 성능 참고
- 검출 비용은 샘플 프레임 수에 비례 — 캡처하려는 가장 짧은 세그먼트를 샘플링된 fps가 커버하도록 `frame_interval`을 선택(예: ≥ 0.5 s 세그먼트를 깨끗이 잡으려면 6 fps 샘플링)
- 트래커는 검출을 연관시키기 위한 충분한 시간 밀도가 필요 — `sampled_frame_rate`가 너무 낮으면(예: < 2 fps) 같은 사람이 반복적으로 새 `track_id`를 부여받을 수 있음
- GPU(CUDA / MPS)는 처리량을 크게 향상
- 첫 실행은 체크포인트 다운로드와 트래커 초기화로 느리며, 이후 실행은 빠름

## 사용자 정의

### 더 밀집된 샘플링

`frame_interval`을 낮추고 `sampled_frame_rate`를 그에 맞게 올리세요. 30 fps 소스에서 2번째 프레임마다 샘플링하면 15 fps:

```bash
model-compose run --input '{"video": "clip.mp4", "frame_interval": 2, "sampled_frame_rate": 15.0}'
```

더 밀집된 샘플링은 런타임을 희생해 트랙 안정성(id 전환 감소)을 향상시킵니다.

### 트래커 교체

BoT-SORT는 ByteTrack 대비 재식별 스타일 피처와 Kalman 필터 개선을 적용합니다. 약간 더 무겁지만 짧은 가림을 넘어 id를 더 안정적으로 유지하는 경우가 많습니다:

```bash
model-compose run --input '{"video": "clip.mp4", "tracker": "botsort"}'
```

두 트래커 모두 ultralytics의 기본 `bytetrack.yaml` / `botsort.yaml` 구성을 사용합니다. 트래커 파라미터(연관 임계값, 버퍼 크기 등)를 튜닝하려면 작업 디렉토리에 같은 이름의 커스텀 YAML을 두세요 — ultralytics가 자동으로 집어듭니다.

### 더 높은 정확도 변형 사용

`model.url`(또는 로컬 다운로드 파일의 경우 `model.path`)을 더 무거운 YOLOv8-pose 체크포인트로 지정:

```yaml
components:
  - id: pose-tracker
    model:
      provider: local
      url: https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8m-pose.pt
```

사용 가능한 변형(정확도 ↑, 속도 ↓): `yolov8n-pose`, `yolov8s-pose`, `yolov8m-pose`, `yolov8l-pose`, `yolov8x-pose`.

### 약한 트랙 필터링

`min_frame_count`를 올리면 소수의 샘플 프레임에서만 나타나는 트랙(보통 노이즈이거나 프레임 가장자리를 잠깐 지나가는 사람)을 폐기합니다:

```bash
model-compose run --input '{"video": "clip.mp4", "min_frame_count": 10}'
```

### 구체화된 프레임 리스트 (비스트리밍)

이 예제는 extractor를 스트리밍 모드로 실행합니다. 전체 프레임 리스트를 먼저 구체화하고 싶다면(예: `for-each` job에서 검사하거나 디스크에 저장) `streaming`을 제거하고 투영을 `[*]`로 바꾸세요:

```yaml
- id: frame-extractor
  type: video-frame-extractor
  driver: ffmpeg
  action:
    video: ${input.video}
    frame_interval: ${input.frame_interval}
    streaming: false
    output: ${result[*].image}
```

`pose-tracking`은 구체화된 리스트와 async iterator 모두 투명하게 처리합니다.

## 문제 해결

### 자주 발생하는 문제

1. **`frame_rate` 불일치**: 타임코드가 맞지 않아 보이면 `sampled_frame_rate`가 `source_fps / frame_interval`과 맞는지 확인하세요. 값이 틀려도 추적 자체는 깨지지 않지만 보고된 모든 타임스탬프가 비례적으로 어긋납니다.
2. **트랙이 반환되지 않음**: 샘플링 레이트를 올리거나(`frame_interval` 낮춤), `min_frame_count`를 낮추거나, `min_confidence`를 낮추세요 — 그 사람이 단일 샘플 프레임에만 등장하거나 임계값 아래에서만 검출되었을 수 있습니다.
3. **같은 인물이 여러 트랙으로 분리됨**: `sampled_frame_rate`를 올리거나(더 밀집된 샘플링) `tracker: botsort`를 시도하세요. 긴 가림은 여전히 새 id를 트리거합니다 — 내장 트래커는 큰 간격에 걸친 외형 기반 재식별을 수행하지 않습니다.
4. **두 사람이 하나의 트랙으로 병합됨**: ByteTrack / BoT-SORT에서는 드물지만, 두 사람이 밀접하게 교차할 때 발생할 수 있습니다. 더 밀집된 샘플링과 BoT-SORT가 도움이 됩니다.
5. **`lap` 설치 실패**: `lap`은 트래커가 사용하는 C 확장입니다. macOS에서는 Xcode 커맨드 라인 도구(`xcode-select --install`)가 필요할 수 있고, Linux에서는 `gcc` 툴체인이 필요합니다.

### 성능 최적화

- **GPU**: 하드웨어에 맞는 CUDA / MPS 빌드의 PyTorch 설치 — ultralytics는 `torch`가 찾는 것을 사용합니다
- **모델 크기**: `yolov8n-pose`가 가장 빠름. 작은 변형이 대상을 놓치는 경우에만(예: 배경의 작은 인물) 단계 상향
- **샘플 레이트**: 가장 큰 레버 — 샘플링 fps를 절반으로 줄이면 런타임이 대략 절반이지만, 너무 희박한 샘플링은 id 안정성을 저하시킴

## 관련 예제

- `pose-detection`: 동일한 BlazePose / YOLO 계열로 단일 이미지 포즈 추정(추적 없음, 비디오 없음)
- `face-tracking`: 얼굴용 아이덴티티 임베딩 기반 대응편
