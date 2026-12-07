# Face Embedding Model Task 예제

이 예제는 model-compose의 내장 `face-embedding` 작업과 dlib의 ResNet 인식 모델을 사용해 얼굴 신원 임베딩을 추출하는 방법을 보여줍니다. 신원 인증, 클러스터링, 유사도 검색에 바로 쓸 수 있는 오프라인 얼굴 벡터를 제공합니다.

## 개요

이 워크플로우는 다음과 같은 로컬 얼굴 임베딩 추출을 제공합니다:

1. **로컬 얼굴 임베딩 모델**: 외부 API 없이 dlib `dlib_face_recognition_resnet_model_v1`을 로컬에서 실행
2. **신원 벡터**: 이미지의 주 얼굴에 대한 128차원 L2 정규화 임베딩 생성
3. **HOG + 랜드마크 정렬**: dlib HOG 얼굴 검출기와 68점 shape predictor로 정렬 후 임베딩
4. **다운스트림 준비 완료**: 반환 임베딩은 벡터 저장소나 유사도 메트릭(코사인/L2)에 바로 투입 가능
5. **자동 모델 관리**: 첫 실행 시 dlib 랜드마크/인식 가중치 로드

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- C++ 컴파일러 툴체인 (dlib은 네이티브 확장을 빌드)
- CMake가 PATH에서 사용 가능
- `dlib`과 `Pillow`가 설치된 Python 환경 (첫 실행 시 자동 설치)

### 모델 설정

두 dlib 모델 파일은 작업 디렉터리 (또는 `landmark_predictor_path` / `recognition_model_path`에 지정한 절대 경로)에 있어야 합니다:

```
shape_predictor_68_face_landmarks.dat
dlib_face_recognition_resnet_model_v1.dat
```

둘 다 공식 dlib 릴리스(sourceforge / dlib.net)에서 배포됩니다. 더 가벼운 랜드마크 모델을 쓰려면 5점 predictor(`shape_predictor_5_face_landmarks.dat`)도 가능합니다 — `landmark_type: 5_point`로 설정하고 `landmark_predictor_path`도 맞춰 주세요.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.jpg" \
     -F 'input={"face_image": "@face"}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 얼굴이 포함된 `face_image` 업로드
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"face_image": "/path/to/face.jpg"}'
   ```

## 컴포넌트 상세

### 얼굴 임베딩 모델 컴포넌트
- **타입**: `face-embedding` 작업의 Model 컴포넌트
- **패밀리**: `dlib`
- **모델**:
  - 랜드마크: `shape_predictor_68_face_landmarks.dat`
  - 인식: `dlib_face_recognition_resnet_model_v1.dat`
- **특징**:
  - 네이티브 HOG 얼굴 검출 + 68점 랜드마크 정렬
  - 128차원 신원 임베딩
  - 기본적으로 L2 정규화 활성화
  - CPU/메모리 제한을 위한 직렬 실행(`max_concurrent_count: 1`)

### 모델 정보: dlib ResNet face recognition
- **개발자**: Davis King (dlib)
- **백본**: ResNet-29 (메트릭 러닝)
- **임베딩 차원**: 128
- **보고된 LFW 정확도**: 약 99.38%
- **라이선스**: Boost Software License 1.0

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|----------|------|------|--------|------|
| `face_image` | image | 예 | - | 얼굴이 하나 이상 포함된 입력 이미지 |
| `upsampling` | int | 아니오 | 1 | HOG 검출 전 피라미드 업샘플 횟수; 작은 얼굴이면 늘릴 것 |
| `detection_threshold` | float | 아니오 | 0.0 | 최소 HOG 검출 점수 (dlib은 부호 있는 점수 사용; 0이면 모두 수용) |
| `num_jitters` | int | 아니오 | 1 | 인코딩 시 재샘플링 횟수; 많을수록 정확하지만 느림 |
| `landmark_type` | string | 아니오 | `68_point` | 랜드마크 predictor: `68_point` 또는 `5_point` |
| `normalize_embeddings` | bool | 아니오 | true | 출력 임베딩 L2 정규화 여부 |

#### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json (number[]) | 주 얼굴의 128차원 신원 임베딩 벡터 |

## 문제 해결

### 자주 발생하는 문제

1. **`dlib` 설치 실패**: CMake와 C++ 컴파일러가 필요 (macOS는 `xcode-select --install`, Debian/Ubuntu는 `build-essential` + `cmake`)
2. **얼굴이 검출되지 않음**: 작은 얼굴이면 `upsampling`을 늘릴 것; 피사체가 정면이고 또렷해야 함
3. **모델 파일을 찾지 못함**: `.dat` 파일 두 개를 작업 디렉터리에 두거나 `model-compose.yml`에 절대 경로 지정
4. **인코딩이 느림**: `num_jitters`를 줄일 것 (기본 1); 지터 하나당 추가 forward pass

### 유사도 임계값

dlib의 표준 신원 임계값은 정규화 임베딩 간 **L2 거리 0.6**입니다. 코사인 환산:

- `cosine > 0.82`: 동일 인물 (높은 신뢰도)
- `cosine 0.70 – 0.82`: 동일 인물 (중간 신뢰도)
- `cosine < 0.70`: 다른 인물

## 관련 예제

- `face-embedding/insightface`: 512차원 임베딩의 더 무거운 ArcFace 백본
- `face-embedding/facenet`: VGGFace2로 학습된 FaceNet / Inception-ResNet-v1
