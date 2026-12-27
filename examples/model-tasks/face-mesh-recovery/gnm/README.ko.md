# Face Mesh Recovery Model Task 예제 (GNM)

이 예제는 model-compose의 내장 `face-mesh-recovery` task와 Google의 **GNM Head Prediction** 모델을 사용하여 단일 이미지에서 조밀한 facial landmark와 head mesh 파라미터를 복원하는 방법을 보여줍니다. 최초 모델 다운로드 이후에는 완전히 로컬에서 동작합니다.

## 개요

워크플로우는 각 입력 이미지에 대해 GNM의 2단계 파이프라인을 실행합니다:

1. **Landmark 회귀 (GLR)** — 이미지 평면 상의 729개 조밀 facial landmark와 선택적으로 landmark별 불확실성(`sigmas`)을 예측합니다.
2. **Mesh 회귀 (GMR)** — landmark로부터 유도된 face crop을 입력받아, GNM identity, expression, head rotation, 카메라 좌표계 translation을 단일 feed-forward pass로 회귀합니다.
3. **반복 detection** — landmark 모델에서 파생된 iterative detector가 crop 이전에 face bounding box를 찾아 좁혀줍니다. 신뢰도가 낮은 detection은 버려집니다.
4. **외부 API 없음** — 최초 모델 fetch 이후에는 오프라인으로 동작하며, 체크포인트는 model-compose의 공용 cache root에 캐시됩니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- 호스트에 Python **≥ 3.12**가 설치되어 있어야 함 (GNM이 `python_requires>=3.12`로 pinning). 컴포넌트에 `virtualenv` 런타임을 설정하여 GNM 설치가 호스트 인터프리터와 격리되도록 합니다.
- 첫 실행 시 인터넷 접근 (git repository 및 GNM 체크포인트 다운로드)
- 선택 사항: CUDA 지원 GPU — GNM이 사용하는 JAX 스택은 기본적으로 CPU에서 실행되며, CUDA가 있으면 투명하게 활용합니다.

### 모델 정보

GNM(Google의 head geometry 모델)은 이 예제에서 호출하는 두 개의 공개 prediction 스택을 제공합니다:

| 모델  | Preset           | 역할                                                    | 비고                                     |
|-------|------------------|---------------------------------------------------------|------------------------------------------|
| GLR   | `vit-large`      | 729 landmark 조밀 회귀 (기본값)                         | 정확도 높음, 느림                        |
| GLR   | `edge-xxs`       | 경량 landmark 회귀                                      | 빠름, edge 배포에 적합                   |
| GMR   | `vit-large`      | Mesh 파라미터 회귀 (identity / expression / pose)       | 현재 공개된 유일한 variant               |

모든 체크포인트는 첫 사용 시 `gnm.prediction`이 다운로드하여 `<model-compose cache root>/gnm/prediction/`에 캐시합니다. 컴포넌트의 `model.path:`를 설정하여 캐시 위치를 재정의할 수 있습니다.

Upstream repo: https://github.com/google/GNM

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

   첫 실행 시 virtualenv를 프로비저닝하고 `google-gnm[predict]`(JAX, optax, ai-edge-litert, Pillow, numpy)을 설치합니다. 이후 실행에서는 환경을 재사용합니다.

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/face.jpg" \
     -F 'input={"image": "@image"}'
   ```

   **Web UI 사용:**
   - http://localhost:8081 열기
   - 얼굴 이미지 업로드
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/face.jpg"}'
   ```

## 컴포넌트 상세

### GNM Face Mesh Recovery 컴포넌트

- **Type**: `face-mesh-recovery` task를 사용하는 Model 컴포넌트
- **Driver**: `custom`
- **Family**: `gnm`
- **Runtime**: `virtualenv` (필수: GNM은 git 전용이며 Python ≥ 3.12를 pinning)
- **Backend**: JAX (기본 CPU, CUDA가 있으면 활용)
- **동시성**: `max_concurrent_count: 1` — 로드된 JAX 그래프는 동시 `predict_from_*` 호출에 대해 thread-safe하지 않음

### 왜 virtualenv 런타임인가?

GNM은 PyPI 릴리스가 없고 git에서만 설치됩니다. 또한 많은 호스트 인터프리터가 제공하는 것보다 더 최신의 Python 버전을 pinning하며, `predict` extra는 다른 컴포넌트와 격리하는 것이 좋은 대형 JAX/optax 스택을 가져옵니다. `model-compose.yml`의 `runtime: virtualenv` 설정은 model-compose가 이 컴포넌트 전용의 venv를 생성하고 재사용하도록 합니다.

## 워크플로우 상세

### "GNM Single-Image Head Mesh Recovery" 워크플로우 (Default)

**설명**: 단일 이미지에서 조밀한 facial landmark와 GNM Head mesh 파라미터를 복원합니다.

#### Job Flow

```mermaid
graph TD
    J1((Default<br/>job))
    C1[GNM Face Mesh Recovery<br/>component]

    J1 -.-> C1
    C1 -.-> |landmarks + mesh params| J1

    Input((Input)) --> J1
    J1 --> Output((Output))
```

#### 입력 파라미터

| 파라미터                  | 타입    | 필수 | 기본값   | 설명                                                                 |
|---------------------------|---------|------|----------|----------------------------------------------------------------------|
| `image`                   | image   | 예   | -        | 단일 입력 얼굴 이미지 (파일 경로, URL, 또는 multipart 업로드).       |
| `return_landmarks`        | boolean | 아니오 | `true` | 729개 조밀 landmark 이미지 좌표를 출력에 포함할지 여부.              |
| `return_landmark_sigmas`  | boolean | 아니오 | `false`| landmark별 예측 불확실성 포함 여부.                                  |
| `return_mesh_params`      | boolean | 아니오 | `true` | GNM identity / expression / rotations / translation 포함 여부.      |
| `return_bounding_box`     | boolean | 아니오 | `true` | Crop에 사용된 face 영역 포함 여부.                                   |
| `min_confidence`          | number  | 아니오 | `0.5`  | Face가 반환되기 위해 필요한 최소 detector 신뢰도 (0.0–1.0).          |

#### 출력 형식

| 필드              | 타입   | 설명                                                                        |
|-------------------|--------|-----------------------------------------------------------------------------|
| `landmarks`       | json   | 729개 `[x, y]` 이미지 평면 landmark 좌표 배열.                              |
| `landmark_sigmas` | json   | Landmark별 예측 불확실성 값 (사용할 수 없을 때 `null`).                     |
| `mesh_params`     | json   | `identity`, `expression`, `rotations`, `translation` 벡터를 담은 객체.      |
| `bounding_box`    | json   | 검출된 face 영역의 `{ "x", "y", "width", "height" }`.                       |
| `confidence`      | number | Detector 신뢰도 점수.                                                       |
| `width`           | number | 원본 이미지 너비 (픽셀).                                                    |
| `height`          | number | 원본 이미지 높이 (픽셀).                                                    |

Face가 검출되지 않거나 모든 detection이 `min_confidence` 미만이면 face 필드가 모두 생략되고 내부적으로 `faces: []`가 반환됩니다. 워크플로우 최상위의 `landmarks` / `mesh_params` / `bounding_box` / `confidence`는 비어 있게 됩니다.

#### 예시 출력

```json
{
  "landmarks": [[312.4, 198.1], [315.2, 201.8], "..."],
  "landmark_sigmas": null,
  "mesh_params": {
    "identity":    [0.0421, -0.0173, "..."],
    "expression":  [0.0023,  0.0412, "..."],
    "rotations":   [[0.998, -0.012, 0.062], "..."],
    "translation": [0.0025, -0.0071, 0.4812]
  },
  "bounding_box": { "x": 182, "y": 96, "width": 268, "height": 304 },
  "confidence": 0.973,
  "width": 1024,
  "height": 1024
}
```

## 커스터마이징

### 경량 landmark preset으로 전환

저사양 하드웨어에서 처리량을 위해 정확도를 trade-off합니다:

```yaml
component:
  landmark_preset: edge-xxs
  mesh_preset: vit-large
```

### 캐시 디렉토리 재정의

GNM은 기본적으로 `<model-compose cache root>/gnm/prediction/`에 체크포인트를 저장합니다. 공유 디스크나 미리 채워진 캐시를 지정하세요:

```yaml
component:
  model:
    path: /mnt/models/gnm
```

### 신뢰도 임계값 상향

애매한 detection을 거부합니다 (신뢰할 수 있는 mesh 파라미터를 기대하는 downstream renderer에 공급할 때 유용):

```yaml
action:
  min_confidence: 0.8
```

### 응답 축소

사용하지 않는 필드를 drop하여 payload를 줄이세요:

```yaml
action:
  return_landmarks: false
  return_landmark_sigmas: false
  return_mesh_params: true
  return_bounding_box: true
```

## 문제 해결

### 자주 발생하는 문제

1. **"Could not find a version that satisfies the requirement python>=3.12"** — 호스트 Python이 virtualenv 런타임에 비해 너무 오래되었습니다. `model-compose up` 실행 전에 Python 3.12 이상을 시스템 전역에 설치하세요 (예: `pyenv` 사용).
2. **첫 실행이 JAX / ai-edge-litert 설치에서 멈춤** — predict extra가 대용량 wheel을 다운로드합니다. 첫 실행에는 몇 분이 걸릴 수 있으며 네트워크 egress를 확인하세요.
3. **에러 없이 빈 결과** — detector가 `min_confidence` 이상의 face를 찾지 못했습니다. 임계값을 낮추거나 이미지에 정면의 프레임이 적절한 face가 포함되어 있는지 확인하세요.
4. **CUDA가 있는데도 GPU가 사용되지 않음** — JAX는 매칭되는 `jaxlib` 빌드를 필요로 합니다. JAX의 설치 매트릭스를 확인하고 컴포넌트의 virtualenv에 GPU 대응 wheel이 있는지 확인하세요.
5. **`vit-large`로 메모리 부족** — `landmark_preset`을 `edge-xxs`로 전환하세요. 현재 mesh 회귀 variant는 더 가벼운 옵션이 없습니다.

## 출력에 대하여

- **Landmark**는 이미지 픽셀 좌표(원점이 좌상단인 `(x, y)`)로 반환됩니다.
- **Mesh 파라미터**는 GNM의 컴팩트한 head 표현입니다. 삼각형 mesh가 아니라 GNM의 shape/expression basis에 대한 *계수*이며, vertex가 필요하면 이 계수를 사용해 GNM 자체 evaluator로 mesh를 복원해야 합니다.
- **Bounding box**는 detector가 iterative refinement 후 좁힌 face 영역이며, GMR crop이 아닙니다. GMR crop은 이 box에서 GMR 자체의 expansion factor를 사용하여 내부적으로 유도됩니다.
