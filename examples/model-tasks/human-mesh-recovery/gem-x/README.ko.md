# 휴먼 메시 복원 예제 — GEM-X

이 예제는 model-compose의 `human-mesh-recovery` 태스크를 통해 **NVIDIA GEM-X**로 단일 이미지에서 SOMA 바디 파라미터와 포즈가 적용된 3D 메시를 복원하는 방법을 보여줍니다.

## 개요

GEM-X는 DINOv3 ViT-H/16+ 백본과 트랜스포머 기반 포즈 헤드로 잘라낸 인물 패치에서 SOMA 파라메트릭 바디 모델을 회귀합니다. 드라이버가 YOLOX-X 사람 검출기를 함께 번들링하므로 사용자는 잘라내지 않은 RGB 이미지만 제공하면 됩니다. 검출기가 사람을 찾아 정사각형 크롭을 만들고, 포즈 헤드는 max-side focal 기반의 핀홀 카메라 아래에서 각 크롭에 대해 실행됩니다.

SMPL/SMPL-X 기반 파이프라인과 달리 **SOMA는 게이팅되지 않습니다** — 모델 가중치와 지오메트리 에셋 번들 모두 NVIDIA가 공개 배포하므로 기본 실행에 라이선스 동의나 수동 다운로드가 필요 없습니다.

이 워크플로우는 복원된 포즈 데이터와 3D 메시를 함께 담은 dict를 반환합니다:

1. **SOMA 파라미터** — 포즈 헤드가 회귀하는 76개 로컬 관절 회전 + 아이덴티티/셰이프 계수.
2. **3D 관절** — 카메라 좌표계에서의 관절 위치 (미터).
3. **2D 관절** — 입력 이미지에 투영된 관절 위치 (옵션).
4. **메시** — SOMA 바디 정점과 삼각형 토폴로지가 담긴 포즈 적용 GLB. glTF의 +Y-up 프레임으로 회전되어 뷰어에서 인물이 똑바로 서게 렌더링됩니다.
5. **카메라** — GEM-X가 사용한 크롭별 translation, 주점, 정사각형 크롭 크기 (옵션).
6. **바운딩 박스**와 **검출 스코어** — 포즈 헤드가 처리한 YOLOX 크롭과 그 신뢰도.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능.
- CUDA 지원 GPU (Ampere 이상 권장). CPU/MPS는 지원하지 않습니다 — ViT-H 백본과 ONNX 사람 검출기 모두 이 드라이버에서 CUDA 전용 경로입니다.
- GEM-X, `py-soma-x`, 최신 torch를 설치할 수 있는 Python 환경 — 최초 실행 시 격리된 `.venv/gem-x`에 자동으로 설치됩니다.

### 라이선스

- **GEM-X 코드**: Apache-2.0. 적응된 손 처리 및 소스 카메라 복원 부분은 파일 단위로 `LicenseRef-OpenMDW-1.1` 예외가 적용됩니다.
- **GEM-X 모델 가중치**: [NVIDIA Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/). 라이선스 조항 아래에서 상업적 사용이 허용됩니다.
- **SOMA-X 에셋**: 동일한 NVIDIA Open Model License 아래 공개 재배포 가능하며 `v0.3.3` 에셋 리비전에 고정되어 있습니다.
- **YOLOX-X HumanArt 검출기**: Apache-2.0. OpenMMLab `mmpose` 릴리스 아카이브에서 가져옵니다.

### 환경 설정

예제 디렉토리로 이동:
```bash
cd examples/model-tasks/human-mesh-recovery/gem-x
```

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 최초 실행 시 `.venv/gem-x`를 생성하고, torch + transformers + `py-soma-x`와 GitHub의 upstream `gem` 패키지를 설치한 뒤 세 개의 번들을 내려받습니다: `nvidia/GEM-X`에서 GEM-X 바디 체크포인트(~2GB), `nvidia/SOMA-X @ v0.3.3`에서 SOMA 지오메트리 에셋(~200MB), OpenMMLab에서 YOLOX HumanArt ONNX 아카이브(~370MB). 산출물은 `~/.cache/mindor/models/` 하위에 캐시됩니다. 컨트롤러가 준비되기까지 10-20분 정도 소요됩니다.

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 최소 호출 — SOMA 파라미터, 3D 관절, GLB 메시 복원
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img"}'

   # 그룹 장면 — 최대 5명 복원 (출력은 여전히 person[0] 기준으로 노출됩니다)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/group.jpg" \
     -F 'input={"image": "@img", "max_person_count": 5}'

   # 2D 관절 투영과 크롭별 카메라 추가
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "img=@/path/to/photo.jpg" \
     -F 'input={"image": "@img", "return_joints_2d": true, "return_camera": true}'
   ```

   **Web UI 사용:**
   - Web UI 접속: http://localhost:8081
   - `image` 업로드
   - 필요에 따라 `max_person_count`를 설정하거나 `return_joints_2d` / `return_camera`를 토글, 혹은 어두운 장면에서는 `min_confidence`를 낮추세요
   - "Run Workflow" 클릭 → 3D 뷰어에 포즈 적용된 GLB가 표시되고, 함께 복원된 SOMA 메타데이터 / 관절이 나란히 출력됩니다

## 설정 참조

### 컴포넌트 필드

| 필드               | 설명                                                                                                                      | 기본값  |
|--------------------|---------------------------------------------------------------------------------------------------------------------------|---------|
| `task`             | `human-mesh-recovery` 고정.                                                                                               | —       |
| `driver`           | `custom` 고정.                                                                                                            | —       |
| `family`           | `gem-x` 고정.                                                                                                             | —       |
| `model`            | GEM-X 바디 체크포인트 소스. 기본값은 `body_s240000.ckpt` + `body_config.json` 만 필터링한 `nvidia/GEM-X`이며, 미러나 미리 받은 디렉토리로 덮어쓸 수 있습니다. | auto    |
| `soma`             | SOMA 0.3.3 지오메트리 에셋 번들. 기본값은 HuggingFace의 `nvidia/SOMA-X @ v0.3.3`이며, 에어갭 배포 시 로컬 경로로 덮어쓸 수 있습니다. | auto    |
| `person_detector`  | YOLOX-X HumanArt ONNX. 기본값은 OpenMMLab 릴리스 아카이브(자동 추출)이며, 로컬 `.onnx` 파일이나 다른 검출기 아카이브로 덮어쓸 수 있습니다. | auto    |
| `device`           | 연산 장치. `cuda`로 해석되어야 합니다 — GEM-X는 CPU/MPS를 지원하지 않습니다.                                              | `auto`  |

### 액션 필드

| 필드                    | 설명                                                                                        | 기본값  |
|-------------------------|---------------------------------------------------------------------------------------------|---------|
| `image`                 | 입력 이미지 (단일, 리스트, 또는 스트림).                                                    | —       |
| `max_person_count`      | 이미지당 복원할 최대 인원 수. 검출 신뢰도 순으로 선택됩니다.                                | `1`     |
| `return_joints_3d`      | 각 인물에 3D 관절 위치(미터, 카메라 좌표계)를 포함할지 여부.                                | `true`  |
| `return_joints_2d`      | 각 인물에 2D 투영 관절 위치를 포함할지 여부.                                                | `false` |
| `return_vertices`       | 각 인물에 원시 SOMA 정점을 포함할지 여부.                                                   | `false` |
| `return_mesh`           | 각 인물에 포즈 적용된 GLB 메시 파일을 포함할지 여부.                                        | `true`  |
| `return_camera`         | 각 인물에 크롭별 카메라 파라미터(translation, 주점, 크롭 크기)를 포함할지 여부.             | `false` |
| `return_metadata`       | 각 인물에 포즈 헤드가 회귀한 SOMA 파라미터를 포함할지 여부.                                 | `true`  |
| `params.min_confidence` | 포즈 헤드 실행 전에 적용되는 검출기 신뢰도 임계값.                                          | `0.5`   |
| `params.rescale_factor` | 포즈 헤드에 입력하기 전에 각 검출 인물 주변에 적용되는 정사각형 크롭 확대 배율.             | `1.2`   |

## 참고 사항

- **이미지별 출력 구조**: 태스크는 `{"people": [...], "width": W, "height": H}` 형태를 반환합니다. 예제의 워크플로우가 `people[0]`을 `mesh`, `metadata`, `joints_3d`, `joints_2d`, `camera`, `bounding_box`, `score`로 풀어 출력합니다. 검출기가 `min_confidence` 이상인 사람을 찾지 못하면 `people`은 빈 배열이고, 풀어진 필드들은 null이 됩니다.
- **SOMA vs SMPL**: GEM-X는 SMPL이 아닌 SOMA 파라미터를 회귀합니다. 토폴로지, 관절 수(76 로컬 회전), 메시 정점 레이아웃이 SMPL/SMPL-X와 다르므로, SOMA 출력은 SMPL 리타겟팅 파이프라인과 리깅 없이 그대로 호환되지 않습니다.
- **GLB 방향**: 내보낸 메시는 X축 기준 180° 회전되어 있어, +Y-up을 사용하는 glTF 뷰어에서 인물이 똑바로 서게 렌더링됩니다. GEM-X의 내부 카메라 프레임은 +Y down / +Z forward 입니다.
- **카메라 모델**: GEM-X는 명시적 intrinsics가 제공되지 않으면 max-side focal 추정(`focal = max(width, height)`)을 사용하는 원근 핀홀 카메라를 씁니다. 반환되는 translation은 월드 좌표가 아니라 카메라 좌표계 기준입니다.
- **손과 모션 지원**: 이 예제는 단일 이미지에서 바디 포즈 복원만 다룹니다. GEM-X upstream은 손(게이팅된 `nvidia/EgoHand-v1`)과 비디오 모션 모델도 제공하지만 아직 이 드라이버에 연결되어 있지 않습니다.
- **격리된 런타임**: 모델 워커는 `.venv/gem-x`에서 실행되어 GEM-X의 torch>=2.10 및 `transformers==5.3.0` 핀이 컨트롤러의 site-packages와 충돌하지 않습니다. 드라이버는 컨트롤러의 네이티브 환경에서 실행되는 것을 거부합니다.
- **CUDA 필수**: non-CUDA 호스트에서는 깨진 경로로 fallback 하지 않고 로드 자체를 거부합니다.
- **VRAM**: 1인 이미지에서 피크 VRAM 약 6-8GB, 1080p 5인 그룹 장면에서 약 10-12GB 입니다. 16GB 소비자용 카드로 일반적인 단체 사진은 무리없이 처리할 수 있습니다. NVIDIA 모델 카드에 표기된 A100 80GB는 학습 기준이지 추론 기준이 아닙니다.
- **최초 실행은 느림**: venv 프로비저닝과 가중치/에셋 다운로드로 최초 시작 시 10-20분 정도 걸립니다. 이후 실행은 캐시된 venv와 산출물을 재사용합니다.
