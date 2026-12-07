# 휴먼 메시 복원 예제 — HMR2

이 예제는 model-compose의 `human-mesh-recovery` 태스크를 통해 **HMR2.0 (4D-Humans)** 로 단일 이미지에서 SMPL 바디 파라미터와 포즈가 적용된 3D 메시를 복원하는 방법을 보여줍니다.

## 개요

HMR2는 입력 이미지에 보이는 각 인물의 셰이프(β), 포즈(θ), 카메라 파라미터를 회귀하여 SMPL 호환 파라메트릭 바디를 생성합니다. 드라이버가 사람 검출용 ViTDet을 함께 번들링하므로 사용자는 잘라내지 않은 RGB 이미지만 제공하면 됩니다. 검출기가 사람을 찾아 각자 주위를 정사각형 패치로 잘라내고, HMR2는 그 패치에서 실행됩니다.

이 워크플로우는 복원된 포즈 데이터와 3D 메시를 함께 담은 dict를 반환합니다:

1. **SMPL 파라미터** (`global_orient`, `body_pose`, `betas`) — 리타겟팅, 애니메이션, 물리 시뮬레이션 등에 그대로 사용할 수 있는 회귀 타겟입니다.
2. **3D 관절** — 루트 중심, 미터 단위의 SMPL 44 관절 위치.
3. **2D 관절** — 입력 이미지에 투영된 관절 위치 (옵션).
4. **메시** — SMPL 6890 정점과 삼각형 토폴로지가 담긴 포즈 적용된 GLB. glTF의 +Y-up 프레임으로 회전되어 뷰어에서 인물이 똑바로 서게 렌더링됩니다.
5. **카메라** — HMR2의 약원근(weak-perspective) 카메라를 초점거리 + 이동 + 주점 형태로 (옵션).
6. **바운딩 박스**와 **검출 스코어** — HMR2가 처리한 ViTDet 크롭과 그 신뢰도.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능.
- CUDA 지원 GPU. CPU/MPS는 지원하지 않습니다 — Detectron2와 HMR2의 ViT 백본이 CUDA 전용입니다.
- Detectron2와 upstream `hmr2` 패키지를 설치할 수 있는 Python 환경 — 최초 실행 시 격리된 `.venv/hmr2`에 자동으로 설치됩니다.

### SMPL 바디 모델 (필수)

HMR2는 SMPL 라이선스로 게이팅된 SMPL 바디 모델로 파라미터를 회귀합니다. neutral 바디 모델 `.pkl`을 수동으로 받아야 합니다:

1. [smpl.is.tue.mpg.de](https://smpl.is.tue.mpg.de/) 에서 가입하고 라이선스에 동의하세요.
2. "SMPL for Python users" 페이지에서 SMPL v1.0.0 `basicmodel_neutral_lbs_10_207_0_v1.0.0.pkl` (또는 v1.1.0 상당 파일)을 다운로드하세요.
3. 컴포넌트의 `smpl_model`이 그 파일을 가리키게 설정합니다. 예제 YAML은 `models/smpl/basicmodel_neutral_lbs_10_207_0_v1.1.0.pkl` 경로를 가정합니다.

SMPL 파일이 없으면 HMR2는 모델 로드 시점에 초기화에 실패합니다.

### 라이선스

- **HMR2 (4D-Humans)**: MIT License.
- **ViTDet / Detectron2**: Apache 2.0.
- **SMPL 바디 모델**: Max Planck Institute로부터 상업용 라이선스를 구매하지 않는 한 연구 목적으로만 사용 가능합니다. 모델 파라미터를 제품에 내장하기 전에 [SMPL 라이선스](https://smpl.is.tue.mpg.de/bodylicense.html)를 반드시 확인하세요.

### 환경 설정

예제 디렉토리로 이동:
```bash
cd examples/model-tasks/human-mesh-recovery/hmr2
```

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 최초 실행 시 `.venv/hmr2`를 생성하고, torch + Detectron2 + `hmr2`를 설치한 뒤, upstream 4D-Humans 프로젝트 페이지에서 HMR2 번들(ViT 백본 + ViTDet 검출기 + 모델 설정, 약 2GB)을 내려받습니다. 캐시 위치는 `~/.cache/mindor/models/hmr2` 입니다. 컨트롤러가 준비되기까지 5-15분 정도 소요됩니다.

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 최소 호출 — SMPL 파라미터, 3D 관절, GLB 메시 복원
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img"}'

   # 그룹 장면 — 최대 5명 복원 (출력은 여전히 person[0] 기준으로 노출됩니다)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/group.jpg" \
     -F 'input={"image": "@img", "max_person_count": 5}'

   # 2D 관절 투영과 약원근 카메라 추가
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img", "return_joints_2d": true, "return_camera": true}'
   ```

   **Web UI 사용:**
   - Web UI 접속: http://localhost:8081
   - `image` 업로드
   - 필요에 따라 `max_person_count`를 설정하거나 `return_joints_2d` / `return_camera`를 토글, 혹은 어두운 장면에서는 `min_confidence`를 낮추세요
   - "Run Workflow" 클릭 → 3D 뷰어에 포즈 적용된 GLB가 표시되고, 함께 복원된 SMPL 메타데이터 / 관절이 나란히 출력됩니다

## 설정 참조

### 컴포넌트 필드

| 필드          | 설명                                                                                      | 기본값   |
|---------------|-------------------------------------------------------------------------------------------|----------|
| `task`        | `human-mesh-recovery` 고정.                                                               | —        |
| `driver`      | `custom` 고정.                                                                            | —        |
| `family`      | `hmr2` 고정.                                                                              | —        |
| `model`       | HMR2 번들 소스. 기본값은 upstream 4D-Humans 타르볼이며 `~/.cache/mindor/models/hmr2` 에 캐시됩니다. 미러나 미리 받은 디렉토리를 가리키도록 덮어쓸 수 있습니다. | auto     |
| `smpl_model`  | 게이팅된 SMPL neutral `.pkl` 파일 경로.                                                   | —        |
| `device`      | 연산 장치. `cuda`로 해석되어야 합니다 — HMR2는 CPU/MPS를 지원하지 않습니다.               | `auto`   |

### 액션 필드

| 필드                    | 설명                                                                                          | 기본값  |
|-------------------------|-----------------------------------------------------------------------------------------------|---------|
| `image`                 | 입력 이미지 (단일, 리스트, 또는 스트림).                                                      | —       |
| `max_person_count`      | 이미지당 복원할 최대 인원 수. 검출 신뢰도 순으로 선택됩니다.                                  | `1`     |
| `return_joints_3d`      | 각 인물에 3D 관절 위치(미터, 루트 중심)를 포함할지 여부.                                      | `true`  |
| `return_joints_2d`      | 각 인물에 2D 투영 관절 위치를 포함할지 여부.                                                  | `false` |
| `return_vertices`       | 각 인물에 원시 SMPL 정점(6890×3)을 포함할지 여부.                                             | `false` |
| `return_mesh`           | 각 인물에 포즈 적용된 GLB 메시 파일을 포함할지 여부.                                          | `true`  |
| `return_camera`         | 각 인물에 약원근 카메라 파라미터를 포함할지 여부.                                             | `false` |
| `return_metadata`       | 각 인물에 SMPL 파라미터(`global_orient`, `body_pose`, `betas`)를 포함할지 여부.               | `true`  |
| `params.min_confidence` | HMR2 실행 전에 적용되는 검출기 신뢰도 임계값.                                                 | `0.5`   |
| `params.rescale_factor` | 각 검출된 인물 주변 바운딩 박스에 적용되는 리스케일 팩터. 모델 입력으로 자르기 전에 사용됩니다. | `2.0`   |

## 참고 사항

- **이미지별 출력 구조**: 태스크는 `{"people": [...], "width": W, "height": H}` 형태를 반환합니다. 예제의 워크플로우가 `people[0]`을 `mesh`, `metadata`, `joints_3d`, `joints_2d`, `camera`, `bounding_box`, `score`로 풀어 출력합니다. 검출기가 `min_confidence` 이상인 사람을 찾지 못하면 `people`은 빈 배열이고, 풀어진 필드들은 null이 됩니다.
- **GLB 방향**: 내보낸 메시는 X축 기준 180° 회전되어 있어, +Y-up을 사용하는 glTF 뷰어에서 인물이 똑바로 서게 렌더링됩니다. HMR2의 내부 프레임은 이미지 정렬(+Y down)입니다.
- **SMPL 전용**: HMR2는 손 관절(MANO)이나 얼굴 표정(FLAME)을 회귀하지 않습니다. 표현력 있는 전신(SMPL-X)이 필요하면 다른 드라이버 family를 연결할 수 있지만, 이 예제에는 포함되어 있지 않습니다.
- **약원근 카메라**: HMR2의 카메라는 자른 패치 프레임 기준 (scale, tx, ty) 약원근 추정치이며, 월드 좌표의 완전한 원근 카메라가 아닙니다. 보고되는 `focal_length`는 관절을 미터 단위로 올리기 위해 학습 시 사용된 상수값입니다.
- **격리된 런타임**: 모델 워커는 `.venv/hmr2`에서 실행되어 Detectron2의 torch 핀이 컨트롤러의 site-packages와 충돌하지 않습니다. 드라이버는 컨트롤러의 네이티브 환경에서 실행되는 것을 거부합니다.
- **CUDA 필수**: non-CUDA 호스트에서는 깨진 경로로 fallback 하지 않고 로드 자체를 거부합니다.
- **VRAM**: 1인 이미지에서 피크 VRAM 약 4GB, 1080p 5인 그룹 장면에서 약 6GB 입니다. 12GB 소비자용 카드로 일반적인 단체 사진은 무리없이 처리할 수 있습니다.
- **최초 실행은 느림**: venv 프로비저닝과 가중치 다운로드로 최초 시작 시 5-15분 정도 걸립니다. 이후 실행은 캐시된 venv와 산출물을 재사용합니다.
