# Face Tracking Model Task 예제 (YOLO)

이 예제는 Ultralytics YOLO 얼굴 검출기와 ByteTrack / BoT-SORT 트래커를 model-compose의 내장 `face-tracking` 작업으로 결합하여 비디오 프레임 전반에서 얼굴을 추적하는 방법을 보여줍니다. 업로드한 비디오에서 일정한 간격으로 프레임을 샘플링하고, 검출한 뒤 Ultralytics 트래커가 프레임 사이를 연결하여 각 얼굴에 지속되는 트랙 ID를 부여합니다. 결과는 인물별 세그먼트가 타임코드로 정리된 리포트입니다.

## 개요

이 워크플로우는 경량 얼굴 추적을 제공합니다:

1. **YOLO 얼굴 검출기**: adetailer 허브의 `face_yolov8n.pt`(~6MB)를 로컬에서 실행
2. **프레임 샘플링**: ffmpeg으로 사용자가 지정한 간격으로 입력 비디오에서 프레임 추출
3. **Ultralytics 트래커**: 검출 결과를 ByteTrack(기본) 또는 BoT-SORT에 넘겨 위치·움직임으로 트랙 ID 유지
4. **세그먼트 집계**: 프레임별 타임스탬프를 트랙별 `start_time / end_time / duration` 구간으로 병합
5. **자동 모델 관리**: 첫 실행 시 HuggingFace에서 YOLO 가중치를 다운로드하여 로컬에 캐시, 이후 재사용

InsightFace 변형과 달리 YOLO 얼굴 모델은 bounding box만 반환합니다. 아이덴티티 임베딩이 없으므로 코사인 클러스터링이 아닌 공간적 연관으로 추적하며, 컷이 바뀌거나 오래 사라졌다 돌아온 동일 인물은 재식별하지 않습니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- ffmpeg가 설치되어 PATH에서 사용 가능 (프레임 추출용)
- YOLO 실행을 위한 충분한 시스템 리소스 (권장: 4GB+ RAM)
- `ultralytics`와 `torch`가 있는 Python 환경 (첫 실행 시 자동 설치)

### 모델 설정

기본 `face_yolov8n.pt` 체크포인트는 첫 실행 시 adetailer HuggingFace 저장소에서 자동으로 다운로드되어 `~/.cache/mindor/models/ultralytics/`에 캐시됩니다. 미리 받아둔 복사본을 쓰려면 `model-compose.yml`의 전체 `model:` 블록 주석을 풀고 `path`를 로컬 `.pt` 파일로 지정하세요.

### 환경 구성

예제 디렉토리로 이동:

```bash
cd examples/model-tasks/face-tracking/yolo
```

별도 구성은 필요하지 않습니다 — 첫 실행이 모델을 자동으로 받아옵니다.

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
     -F 'input={"video": "@clip", "frame_interval": 15, "sampled_frame_rate": 2.0}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - `video` 파일 업로드
   - 필요 시 `frame_interval` / `sampled_frame_rate` / `min_confidence` / `tracker` 조정
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"video": "/path/to/video.mp4", "frame_interval": 15, "sampled_frame_rate": 2.0}'
   ```

## 컴포넌트 상세

### Frame Extractor 컴포넌트
- **Type**: `video-frame-extractor`
- **Driver**: `ffmpeg`
- **목적**: 일정 간격으로 프레임을 샘플링하여 tracker에 이미지 스트림으로 흘려보냄
- **스트리밍**: 활성화. 각 청크의 `image`만 투영하여 긴 영상도 전체를 버퍼링하지 않음

### Face Tracking Model 컴포넌트
- **Type**: `face-tracking` 작업의 Model 컴포넌트
- **Family**: `yolo` (custom 드라이버, Ultralytics 기반)
- **Model**: `Bingsu/adetailer/face_yolov8n.pt` (첫 실행 시 자동 다운로드)
- **Tracker**: `bytetrack` (기본) 또는 `botsort` — Ultralytics 연관 알고리즘 선택
- **기능**:
  - 프레임별 얼굴을 검출하고 위치·움직임 기반으로 지속적인 트랙 ID 부여
  - 트랙별 세그먼트(`start_time` / `end_time` / `duration`)를 H:MM:SS.mmm 타임코드로 출력
  - 아이덴티티 임베딩 없음 — 스키마가 `return_embedding: false`만 허용
  - GPU 메모리 제한을 위한 직렬 실행 (`max_concurrent_count: 1`)

### 모델 정보: YOLOv8-n Face
- **제공자**: Bingsu / adetailer
- **백본**: YOLOv8-n (~3.2M 파라미터)
- **출력**: 얼굴 bounding box와 confidence (landmark·성별·나이 없음)
- **가중치 허브**: [Bingsu/adetailer](https://huggingface.co/Bingsu/adetailer)
- **라이선스**: 체크포인트는 Ultralytics YOLOv8 가중치를 재사용 (AGPL-3.0). 연구·오픈소스는 AGPL 아래 자유롭게 사용 가능, 상업적 사용은 Ultralytics 라이선스가 필요합니다.

## 워크플로우 상세

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `video` | video (file) | Yes | - | 입력 비디오 파일 |
| `frame_interval` | number | No | 15 | 추출 시 N번째 프레임마다 샘플링 |
| `sampled_frame_rate` | number | No | 2.0 | *샘플링된* 시퀀스의 초당 프레임 수. `source_fps / frame_interval`로 설정 |
| `min_confidence` | number | No | 0.5 | 얼굴이 충족해야 할 최소 검출 신뢰도 (0–1) |
| `detection_size` | number | No | 640 | 검출기 입력 해상도(픽셀). 긴 변이 이 길이로 리사이즈됨 |
| `iou_threshold` | number | No | 0.45 | NMS에 사용되는 IoU 임계값 |
| `tracker` | string | No | `bytetrack` | Ultralytics 트래커 — `bytetrack` 또는 `botsort` |
| `min_frame_count` | number | No | 2 | 이 값보다 적은 프레임에만 등장하는 트랙 폐기 |
| `merge_gap` | number | No | 0.5 | 이 값(초)보다 짧은 간격의 인접 세그먼트 병합 |
| `return_track_image` | boolean | No | true | 세그먼트마다 검출 박스로 잘라낸 얼굴 크롭 첨부 |
| `return_detection_image` | boolean | No | false | 매 프레임 검출 항목에 얼굴 크롭 첨부 |
| `crop_margin_ratio` | number | No | 0.2 | 반환되는 크롭의 bounding box를 각 변에서 이 비율만큼 확장 |

### 출력 형식

`report`는 `tracks`(검출된 아이덴티티당 세그먼트를 포함한 항목)와 `frame_count`(분석된 샘플 프레임 수)를 가진 JSON 객체입니다. 각 세그먼트는 `start_time`, `end_time`, `duration`, `score`를 포함하며, `return_track_image` 활성화 시 대표 얼굴 크롭 `image`도 포함됩니다.

## 시스템 요구사항

### 최소 요구사항
- **RAM**: 4GB (권장 8GB+)
- **디스크 공간**: YOLOv8-n face 체크포인트 ~10MB
- **CPU**: 현대적인 x86_64 또는 ARM64 프로세서
- **인터넷**: 1회성 모델 다운로드에 필요

### 성능 참고
- YOLOv8-n은 CPU에서 InsightFace의 SCRFD보다 훨씬 빠름
- GPU(CUDA / MPS)에서 처리량이 크게 향상되며, CUDA에서 `precision: float16`을 쓰면 지연이 절반으로 줄어듦
- 첫 실행은 Ultralytics 초기화와 체크포인트 다운로드로 느림. 이후 실행은 빠름

## 사용자 정의

### 더 큰 얼굴 검출기 선택

작은/먼 얼굴 재현율이 더 필요하면 `face_yolov8n.pt`를 `face_yolov8s.pt`나 `face_yolov8m.pt`로 교체하세요. Ultralytics `.pt` 얼굴 체크포인트는 어느 것이든 동작합니다.

### ByteTrack vs BoT-SORT

- `bytetrack`: 더 가볍고 Ultralytics 기본값. 순수하게 움직임·IoU 기반
- `botsort`: 가벼운 ReID 외형 단서를 추가 — 짧은 가림이나 근접 교차에 유리. CPU 비용 소폭 증가

실행 시 `--input '{"tracker": "botsort"}'`로 전환 가능.

## 문제 해결

### 자주 발생하는 문제

1. **작은 얼굴을 놓침**: `detection_size`를 올리거나(예: 960) 더 큰 체크포인트로 전환
2. **같은 인물이 여러 트랙으로 분리됨**: `merge_gap`을 늘려 짧은 간격을 연결하거나, `botsort`로 전환하여 짧은 가림을 더 잘 처리
3. **트랙이 반환되지 않음**: `min_confidence`를 낮추거나(예: 0.3) `min_frame_count`를 낮추세요
4. **`return_embedding` 거부**: YOLO 얼굴 모델은 bounding box만 반환합니다. 아이덴티티 벡터가 필요하면 별도의 `face-embedding` 컴포넌트와 함께 쓰세요

### 성능 최적화

- **GPU**: `device: cuda:0`와 `precision: float16` 조합이 가장 큰 지연 감소
- **검출 크기**: `detection_size`를 416/512로 낮추면 재현율을 희생해 속도 향상
- **샘플 레이트**: 샘플 fps를 절반으로 줄이면 실행 시간도 대략 절반

## 관련 예제

- `face-tracking/insightface`: 아이덴티티 임베딩 기반 트래커로 컷을 넘어 재식별 가능
- `face-embedding`: 정지 이미지에서 단일 아이덴티티 임베딩 추출
- `face-swap`: 소스 이미지의 얼굴 아이덴티티를 타깃 이미지로 전이
