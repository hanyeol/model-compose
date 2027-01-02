# 휴먼 메시 복원 예제 — GVHMR

이 예제는 model-compose의 `human-mesh-recovery` 태스크를 통해 **GVHMR** (ZJU3DV, SIGGRAPH Asia 2024) 로 단일 모노큘러 비디오에서 프레임별 SMPL-X 파라미터와 중력 정렬 월드 카메라 궤적을 복원하는 방법을 보여줍니다.

## 개요

GVHMR는 Gravity-View 좌표계에서 모노큘러 비디오의 월드-그라운드 4D 휴먼 모션을 회귀합니다 — 프레임별 SMPL-X 파라미터와 함께 카메라 축이 아닌 실제 월드의 중력 방향과 일관된 카메라 경로를 출력합니다. 드라이버는 자체적으로 사람 검출기나 2D 키포인트 네트워크를 돌리지 않습니다. 대신 upstream `pose-tracking` 컴포넌트의 출력을 소비하며, SMPL-X 모션 네트워크를 호출하기 전에 내부의 HMR2 ViT 피처 추출기와 SimpleVO 2-view 카메라 솔버만 실행합니다.

예제는 3단계 워크플로우를 제공합니다:

1. **프레임 추출** — `ffmpeg`가 고정 간격으로 비디오 프레임을 샘플링합니다.
2. **포즈 트래킹** — YOLO11x-pose가 한 피사체에 대해 프레임별 바운딩 박스 + COCO-17 키포인트를 생성합니다.
3. **GVHMR 복원** — 프레임 스트림 + 트래커의 검출을 소비하고 시간축 SMPL-X 솔루션을 출력합니다.

워크플로우는 프레임별 포즈 데이터와 선택적 씬 수준 카메라 요약을 담은 dict를 반환합니다:

1. **`poses[]`** — 샘플된 프레임별 항목, 각각 다음을 포함:
   - 초 단위 `timestamp`.
   - **SMPL-X 파라미터** (`global_orient`, `body_pose`, `betas`, `transl`) — 리타겟팅과 애니메이션에 사용 가능한 회귀 타겟.
   - **3D 관절** — 월드 프레임 기준 SMPL-X 관절 위치.
   - **2D 키포인트** — 입력 프레임에 투영됨 (옵션).
   - **정점** — 원시 SMPL-X 정점 위치 (옵션).
   - **메시** — 프레임별 포즈 적용 GLB 파일. glTF의 +Y-up 프레임으로 회전됨.
2. **`camera`** — 추정된 전체 이미지 intrinsics 행렬과 static-camera 가정 사용 여부 (옵션).
3. **`frame_count`, `width`, `height`** — 소비된 클립의 형태 메타데이터.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능.
- CUDA 지원 GPU (예제는 RTX 4090 급을 가정). CPU/MPS는 지원하지 않습니다 — GVHMR의 HMR2 ViT 백본과 SMPL-X 포워드 경로가 CUDA 전용입니다.
- frame-extractor 컴포넌트를 위해 PATH에 `ffmpeg` 설치.
- upstream `gvhmr` 패키지(내부에 pytorch3d + HMR2 ViT 벤더링)와 `pycolmap`을 설치할 수 있는 Python 환경 — 최초 실행 시 격리된 `.venv/gvhmr`에 자동으로 설치됩니다.

### SMPL-X 바디 모델 (필수)

GVHMR는 SMPL-X 라이선스로 게이팅된 SMPL-X 바디 모델로 파라미터를 회귀합니다. neutral 바디 모델 `.npz`를 수동으로 받아야 합니다:

1. [smpl-x.is.tue.mpg.de](https://smpl-x.is.tue.mpg.de/) 에서 가입하고 라이선스에 동의하세요.
2. SMPL-X neutral 모델 (`SMPLX_NEUTRAL.npz`) 을 다운로드하세요.
3. 컴포넌트의 `smplx`가 파일이 있는 디렉토리를 가리키게 설정합니다. 예제 YAML은 `models/smplx` 경로를 가정합니다.

SMPL-X 파일이 없으면 GVHMR는 모델 로드 시점에 초기화에 실패합니다.

### 포즈 트래킹 워커

예제 YAML의 `pose-tracker` 컴포넌트는 원격 `brain-wave` 호스트를 가리키는 `runtime.remote` 블록으로 설정되어 있습니다. 이 호스트는 본 저장소의 개발 환경에 특화된 것이므로, 자체 실행 시에는 **`remote:` 블록을 삭제**(또는 로컬 경로로 교체)해서 트래커가 나머지 워크플로우와 같은 머신의 `.venv/yolo`에서 실행되도록 하세요.

### 라이선스

- **GVHMR 코드**: MIT License (upstream `zju3dv/GVHMR` 참조).
- **SMPL-X 바디 모델**: Max Planck Institute로부터 상업용 라이선스를 구매하지 않는 한 연구 목적으로만 사용 가능합니다. 모델 파라미터를 제품에 내장하기 전에 [SMPL-X 라이선스](https://smpl-x.is.tue.mpg.de/modellicense.html)를 반드시 확인하세요.
- **Ultralytics YOLO11**: AGPL-3.0. 제품 출시 전에 [Ultralytics 라이선스](https://www.ultralytics.com/license)를 반드시 확인하세요.

### 환경 설정

예제 디렉토리로 이동:
```bash
cd examples/model-tasks/human-mesh-recovery/gvhmr
```

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 최초 실행 시 `.venv/gvhmr`와 `.venv/yolo`를 생성하고, torch + upstream `gvhmr` 패키지 + `pycolmap` + `yacs`를 설치한 뒤, `camenduru/GVHMR` HuggingFace 미러에서 GVHMR 번들(~3GB — GVHMR 체크포인트 + HMR2 ViT + VitPose + YOLO + DPVO 에셋)을 내려받습니다. YOLO 트래커는 Ultralytics 릴리스 페이지에서 `yolo11x-pose.pt`(~100MB)를 별도로 가져옵니다. 산출물은 `~/.cache/mindor/models/` 하위에 캐시됩니다. 컨트롤러가 준비되기까지 10-20분 정도 소요됩니다.

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 최소 호출 — 프레임별 SMPL-X 파라미터, 3D 관절, GLB 시퀀스, 카메라 궤적 복원
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/clip.mp4" \
     -F 'input={"video": "@vid"}'

   # 삼각대 샷 — SimpleVO 카메라 솔버 비활성화 (월드 궤적은 초기 포즈에 정렬된 채로 유지됨)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/tripod.mp4" \
     -F 'input={"video": "@vid", "static_camera": true}'

   # 더 높은 샘플링 — 매 프레임 추출 (1초당 대신)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/clip.mp4" \
     -F 'input={"video": "@vid", "frame_interval": 1, "sampled_frame_rate": 30.0}'

   # 다인 영상에서 특정 트랙 피사체 선택 (기본은 가장 긴 트랙)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "vid=@/path/to/crowd.mp4" \
     -F 'input={"video": "@vid", "track_id": 3}'
   ```

   **Web UI 사용:**
   - Web UI 접속: http://localhost:8081
   - `video` 업로드
   - 필요에 따라 `frame_interval`, `sampled_frame_rate`를 설정하거나 `static_camera`를 토글, 혹은 혼잡한 장면에서는 `track_id`를 선택하세요
   - "Run Workflow" 클릭 → 프레임별 메시 + 궤적이 담긴 JSON 페이로드를 다운로드

## 설정 참조

### 컴포넌트 필드 (`gvhmr`)

| 필드      | 설명                                                                                                                      | 기본값  |
|-----------|---------------------------------------------------------------------------------------------------------------------------|---------|
| `task`    | `human-mesh-recovery` 고정.                                                                                               | —       |
| `driver`  | `custom` 고정.                                                                                                            | —       |
| `family`  | `gvhmr` 고정.                                                                                                             | —       |
| `model`   | GVHMR 번들 소스. 기본값은 `camenduru/GVHMR`이며, `ryanrudes/gvhmr`, 자체 미러, 미리 받은 디렉토리로 덮어쓸 수 있습니다.    | auto    |
| `smplx`   | 게이팅된 `SMPLX_NEUTRAL.npz`가 있는 디렉토리.                                                                             | —       |
| `device`  | 연산 장치. `cuda`로 해석되어야 합니다 — GVHMR는 CPU/MPS를 지원하지 않습니다.                                              | `auto`  |

### 액션 필드 (`gvhmr`)

| 필드                    | 설명                                                                                                                      | 기본값  |
|-------------------------|---------------------------------------------------------------------------------------------------------------------------|---------|
| `frames`                | 한 비디오의 순서 있는 프레임 이미지 (보통 `video-frame-extractor` 컴포넌트의 출력).                                       | —       |
| `tracks`                | 프레임별 포즈 트래킹 검출 (바운딩 박스 + COCO-17 키포인트). `return_detections: true`와 `return_keypoints: true`가 설정된 `pose-tracking` 컴포넌트의 출력을 재사용하세요. | —       |
| `frame_rate`            | 샘플된 초당 프레임 수. `timestamps`가 설정되지 않은 경우 필수.                                                            | —       |
| `timestamps`            | 초 단위 프레임별 타임스탬프. 설정되면 `frame_rate`를 덮어씁니다.                                                          | `null`  |
| `return_joints_3d`      | 각 프레임에 3D 관절 위치(미터, 월드 프레임)를 포함할지 여부.                                                              | `true`  |
| `return_vertices`       | 각 프레임에 원시 SMPL-X 정점 위치를 포함할지 여부.                                                                        | `false` |
| `return_mesh`           | 각 프레임에 포즈 적용된 GLB 파일을 포함할지 여부.                                                                         | `true`  |
| `return_camera`         | 결과에 클립 수준 카메라 intrinsics를 포함할지 여부.                                                                       | `true`  |
| `return_metadata`       | 각 프레임에 SMPL-X 파라미터(`global_orient`, `body_pose`, `betas`, `transl`)를 포함할지 여부.                             | `true`  |
| `params.min_confidence` | 반환되는 검출이 도달해야 하는 최소 신뢰도 (공유 베이스 액션 스키마에서 전달됨).                                           | `0.5`   |
| `params.static_camera`  | 삼각대 촬영으로 간주. SimpleVO 2-view 카메라 솔버를 비활성화하고 월드 궤적을 초기 포즈에 고정합니다.                      | `false` |
| `params.focal_length`   | 풀프레임 환산 초점거리 (mm). 미설정 시 파이프라인이 프레임 크기에서 추정합니다.                                           | `null`  |
| `params.track_id`       | 복원할 포즈 트래킹 트랙 ID. 미설정 시 가장 긴 트랙을 선택합니다.                                                          | `null`  |

## 참고 사항

- **클립별 출력 구조**: 태스크는 `{"poses": [...], "frame_count": N, "width": W, "height": H, "camera": {...}}` 형태를 반환합니다. 각 `poses[i]`는 `timestamp`와 액션에서 요청한 `metadata`, `joints_3d`, `vertices`, `mesh` 중 선택된 것을 담습니다. 트래커가 검출을 전혀 반환하지 않으면 드라이버는 에러를 냅니다 — GVHMR는 최소 한 명의 트래킹된 인물이 필요합니다.
- **월드 좌표, 카메라 좌표 아님**: HMR2(카메라 프레임 출력)와 달리 GVHMR는 SMPL-X 파라미터와 관절을 중력 정렬된 월드 프레임으로 반환합니다. SimpleVO 솔버가 모션 네트워크에서 사용되는 카메라→월드 회전 시퀀스를 생성합니다.
- **메시 파일명**: 각 프레임 GLB는 프레임 순서대로 `mesh_0000.glb`, `mesh_0001.glb`, ... 로 명명되어 다운스트림에서 애니메이션 시퀀스로 엮을 수 있습니다.
- **Static-camera fast path**: `static_camera: true` 설정 시 SimpleVO의 SIFT + 2-view 솔버(비학습 단계 중 가장 느림)를 건너뜁니다. 삼각대/흔들림 없는 핸드헬드 샷에 사용하세요. 피사체 움직임은 여전히 모션 솔버가 처리합니다.
- **트랙 갭 채우기**: 포즈 트래커가 어떤 프레임을 놓치면, 드라이버는 마지막 관측된 포즈를 그대로 가져옵니다. 긴 갭에서는 모션 솔버에 편향이 생길 수 있으므로 조밀한 트래커 출력(짧은 프레임 간격 + 강한 검출 신뢰도)을 선호하세요.
- **GLB 방향**: 내보낸 메시는 X축 기준 180° 회전되어 있어, +Y-up을 사용하는 glTF 뷰어에서 인물이 똑바로 서게 렌더링됩니다. GVHMR의 내부 월드 프레임은 +Y down 입니다.
- **격리된 런타임**: 모델 워커는 `.venv/gvhmr`에서 실행되어 `gvhmr`가 벤더링한 pytorch3d + HMR2 ViT 핀이 컨트롤러의 site-packages와 충돌하지 않습니다. 포즈 트래커는 동일한 이유로 자체 `.venv/yolo`를 사용합니다.
- **CUDA 필수**: 두 GPU 워커 모두 non-CUDA 호스트에서는 깨진 경로로 fallback 하지 않고 로드 자체를 거부합니다.
- **VRAM**: GVHMR 워커에서 300프레임 1080p 클립 기준 피크 VRAM 약 4-6GB이고, 포즈 트래커는 자체 GPU에서 약 2GB를 추가로 사용합니다. `remote:` 블록을 삭제하고 장치를 공유하면 두 워커를 한 장의 16GB 카드에 같이 올릴 수 있습니다.
- **최초 실행은 느림**: venv 프로비저닝과 가중치 다운로드로 최초 시작 시 10-20분 정도 걸립니다. 이후 실행은 캐시된 venv와 산출물을 재사용합니다.
