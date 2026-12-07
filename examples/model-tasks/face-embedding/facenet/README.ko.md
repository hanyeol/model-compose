# Face Embedding Model Task 예제

이 예제는 model-compose의 내장 `face-embedding` 작업과 FaceNet(Inception-ResNet-v1)을 사용해 얼굴 신원 임베딩을 추출하는 방법을 보여줍니다. 신원 인증, 클러스터링, 유사도 검색에 바로 쓸 수 있는 오프라인 얼굴 벡터를 제공합니다.

## 개요

이 워크플로우는 다음과 같은 로컬 얼굴 임베딩 추출을 제공합니다:

1. **로컬 얼굴 임베딩 모델**: 외부 API 없이 `facenet-pytorch`의 `InceptionResnetV1`을 로컬에서 실행
2. **신원 벡터**: 이미지의 주 얼굴에 대한 512차원 L2 정규화 임베딩 생성
3. **MTCNN 정렬**: MTCNN으로 얼굴을 검출·정렬한 뒤 임베딩 네트워크에 공급
4. **다운스트림 준비 완료**: 반환 임베딩은 벡터 저장소나 유사도 메트릭(코사인/L2)에 바로 투입 가능
5. **자동 모델 관리**: 첫 실행 시 VGGFace2 사전학습 가중치 다운로드 및 캐시

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- 작동하는 PyTorch 설치 (CPU 또는 GPU)
- `facenet-pytorch`, `torch`, `Pillow`가 설치된 Python 환경 (첫 실행 시 자동 설치)
- 일회성 가중치 다운로드를 위한 첫 실행 시 인터넷 접속

### 모델 설정

`facenet-pytorch`는 첫 실행 시 `vggface2` 사전학습 가중치를 다운로드해 torch hub 캐시(`~/.cache/torch/checkpoints/`)에 저장합니다. 수동 설정은 필요 없습니다.

사전학습 코퍼스를 바꾸려면 컴포넌트 블록에서 `version: casia-webface`로 지정하세요. 선택지는 `vggface2`(기본)와 `casia-webface`입니다.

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
- **패밀리**: `facenet`
- **사전학습**: `vggface2`
- **특징**:
  - 임베딩 전 MTCNN으로 얼굴 검출 및 정렬
  - 160×160 입력 해상도에서 512차원 신원 임베딩
  - 기본적으로 L2 정규화 활성화
  - GPU 메모리 제한을 위한 직렬 실행(`max_concurrent_count: 1`)

### 모델 정보: FaceNet (Inception-ResNet-v1)
- **개발자**: `facenet-pytorch` (Tim Esler) — 원 FaceNet의 PyTorch 포팅
- **백본**: Inception-ResNet-v1
- **사전학습 코퍼스**: VGGFace2 (기본) 또는 CASIA-WebFace
- **임베딩 차원**: 512
- **보고된 LFW 정확도**: 약 99.65% (VGGFace2)
- **라이선스**: MIT

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|----------|------|------|--------|------|
| `face_image` | image | 예 | - | 얼굴이 하나 이상 포함된 입력 이미지 |
| `normalize_embeddings` | bool | 아니오 | true | 출력 임베딩 L2 정규화 여부 |

#### 컴포넌트 레벨 파라미터

| 필드 | 타입 | 기본값 | 설명 |
|------|------|--------|------|
| `version` | string | `vggface2` | 사전학습 코퍼스: `vggface2` 또는 `casia-webface` |
| `params.image_size` | int | 160 | FaceNet 입력 정사각 크기 (픽셀) |
| `params.prewhiten` | bool | true | 임베딩 전 prewhiten 적용 여부 |
| `params.detection_threshold` | tuple(float, float, float) | (0.6, 0.7, 0.7) | MTCNN 임계값 (P-Net / R-Net / O-Net) |
| `params.scale_factor` | float | 0.709 | MTCNN 이미지 피라미드 스케일 팩터 |

#### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json (number[]) | 주 얼굴의 512차원 신원 임베딩 벡터 |

## 문제 해결

### 자주 발생하는 문제

1. **`facenet-pytorch` 설치 실패**: 일치하는 `torch`(CPU/CUDA 빌드)를 먼저 설치한 뒤 `facenet-pytorch`를 설치
2. **얼굴이 검출되지 않음**: `params.detection_threshold`의 첫 값을 낮추거나 (예: 0.5) 피사체가 또렷한지 확인
3. **가중치 다운로드 실패**: 호스트가 `github.com/timesler/facenet-pytorch/releases`에 접근 가능한지 확인
4. **CUDA 메모리 부족**: `params.image_size`를 낮추는 것은 지원되지 않음 — 동시성을 낮추세요(`max_concurrent_count: 1` 유지)

### 유사도 임계값

L2 정규화 임베딩이므로 유사도는 내적입니다:

```python
import numpy as np

def cosine_similarity(a, b):
    return float(np.dot(a, b))
```

VGGFace2 사전학습 임베딩의 통상 임계값:

- `> 0.70`: 동일 인물 (높은 신뢰도)
- `0.50 – 0.70`: 동일 인물 (중간 신뢰도)
- `< 0.50`: 다른 인물

## 관련 예제

- `face-embedding/insightface`: onnxruntime 기반 ArcFace 임베딩
- `face-embedding/dlib`: 경량 dlib ResNet-29, 128차원 임베딩
