# Video Gradual Scene Detector 예제

이 예제는 `video-gradual-scene-detector` 컴포넌트로 하드 컷 디텍터가 못 보는 씬 경계 — 페이드, 디졸브, 와이프, 슬라이드 — 를 잡는 방법을 보여준다.

## 개요

하드 컷 디텍터(예: PySceneDetect)는 "한 프레임이 바로 다음 샷"인 경계를 본다 — 프레임 간 큰 변화. 점진적 전환은 여러 프레임에 걸쳐 그림이 서서히 바뀌므로 각 스텝은 작고 하드 컷 디텍터가 안 걸린다. 이 예제는 2개 워크플로우를 제공한다:

1. **Gradual Only**: 비디오에서 점진적 전환만 스캔해서 리턴
2. **Hard Cuts + Gradual**: PySceneDetect(하드 컷) + 점진적 스캐너를 조합해, 두 종류 경계를 모두 커버하되 중복 보고 없이

## 준비

### 사전 요구사항

- model-compose가 PATH에 설치되어 있어야 함
- FFmpeg 설치 (`video-frame-extractor`가 요구)
- Python 의존성은 첫 실행 시 자동 설치:
  - `numpy`, `opencv-python` (점진적 스캐너용)
  - `scenedetect[opencv]` (`cut-detector` 워크플로우용)

### 설정

이 예제 디렉토리로 이동:
```bash
cd examples/media-processing/video-gradual-scene-detector
```

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

   서비스가 시작되면:
   - API 엔드포인트: http://localhost:8080/api
   - Web UI: http://localhost:8081

2. **워크플로우 실행:**

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 드롭다운에서 워크플로우 선택
   - 비디오 파일 업로드
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   # 점진적 전환만
   model-compose run detect-gradual --input '{"video": "/path/to/video.mp4"}'

   # 하드 컷 + 점진적 전환 결합
   model-compose run detect-all-boundaries --input '{"video": "/path/to/video.mp4"}'
   ```

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "workflow=detect-gradual" \
     -F "video=@/path/to/video.mp4"
   ```

## 컴포넌트 설명

### Video Gradual Scene Detector 컴포넌트

- **Type**: `video-gradual-scene-detector`
- **목적**: 디코딩된 프레임 시퀀스에서 페이드 / 디졸브 / 와이프 / 슬라이드를 스캔
- **드라이버**:
  - `opencv` - Farneback 옵티컬 플로우 게이팅 스캐너 (현재 유일)

### `video-scene-detector`와의 조합

- `video-scene-detector`는 비디오 파일에서 바로 하드 컷을 찾음
- `video-gradual-scene-detector`는 디코딩된 프레임(from `video-frame-extractor`)과 선택적 `known_boundaries` 리스트를 받음 — 해당 경계 주변 윈도우는 건너뛰어 같은 경계가 중복 보고되지 않음

## 워크플로우 상세

### 1. Detect Gradual Transitions

**ID**: `detect-gradual`
**설명**: 비디오에서 점진적 전환만 스캔.

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|-----------|------|----------|---------|-------------|
| `video` | file | 예 | - | 분석할 비디오 파일 |

### 2. Detect Hard Cuts + Gradual Transitions

**ID**: `detect-all-boundaries`
**설명**: 한 비디오에서 하드 컷과 점진적 전환을 모두 찾음. 출력에 두 리스트 모두 포함.

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|-----------|------|----------|---------|-------------|
| `video` | file | 예 | - | 분석할 비디오 파일 |

### 출력 형식

각 점진적 전환 레코드:

| 필드 | 타입 | 설명 |
|-------|------|-------------|
| `start_frame` | integer | 아직 이전 샷을 보여주는 마지막 프레임 |
| `end_frame` | integer | 완전히 새 샷으로 넘어간 첫 프레임 |
| `boundary_frame` | integer | 새 샷이 take over 하는 프레임 (progress가 0.5 교차) |
| `frame_rate` | number | 윈도우 길이 변환에 사용된 소스 프레임 레이트 |

#### 예시 출력 (`detect-gradual`)

```json
{
  "gradual": [
    {
      "start_frame":    412,
      "end_frame":      428,
      "boundary_frame": 420,
      "frame_rate":      30.0
    }
  ]
}
```

#### 예시 출력 (`detect-all-boundaries`)

```json
{
  "hard_cuts": [
    { "index": 0, "start_frame": 0,   "end_frame": 370, ... },
    { "index": 1, "start_frame": 370, "end_frame": 860, ... }
  ],
  "gradual": [
    { "start_frame": 412, "end_frame": 428, "boundary_frame": 420, "frame_rate": 30.0 }
  ]
}
```

## 커스터마이징

### 스캐너 튜닝

`model-compose.yml`을 열어 gradual detector 액션 아래에 `opencv` 드라이버 필드를 추가:

```yaml
- id: gradual-detector
  type: video-gradual-scene-detector
  driver: opencv
  action:
    frames: ${input.frames}
    frame_rate: 30
    window_lengths: ["200ms", "350ms", "600ms", "1s", "1.5s"]
    plateau_share: 0.3
    motion_warp_threshold: 0.45
    endpoint_min_std: 12.0
```

| 필드 | 기본값 | 역할 |
|-------|---------|-------------|
| `window_lengths` | `["200ms", "350ms", "600ms", "1s", "1.5s"]` | 각 위치에서 스캐너가 시도할 전환 길이 후보 |
| `plateau_share` | `0.3` | "이전"과 "이후"가 윈도우 전체 변화 대비 얼마나 steady 해야 하는지 |
| `motion_warp_threshold` | `0.45` | 낮출수록 팬/줌 거부가 엄격 (실제 전환도 떨어뜨릴 수 있음) |
| `endpoint_min_std` | `12.0` | 평평한 바탕 위 페이드(검은 화면 위 타이틀 카드) 거부. 그런 걸 감지하고 싶으면 낮춤 |

### 프레임 레이트가 중요

익스트랙터의 `frame_rate`를 소스의 네이티브 레이트로 설정하라. 다운샘플(예: 30 fps 소스에 `frame_rate: 10`)하면 짧은 전환(빠른 와이프, 플래시)이 몇 프레임으로 압축되어 plateau/ramp/plateau 구조가 읽히지 않는다.

### 이 디텍터는 분류하지 않음

경계를 찾지만 페이드 / 디졸브 / 와이프 / 슬라이드로 라벨링하지는 않는다. 각 경계에 종류를 부여하려면 뒤에 `video-scene-transition-classifier`를 체인하라.
