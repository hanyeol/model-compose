# Image-Text Scoring 모델 태스크 예제 (SigLIP)

이 예제는 model-compose의 내장 `image-text-scoring` 태스크로 로컬 SigLIP 모델을 사용해 이미지와 캡션의 정합도를 점수화하는 방법을 보여줍니다. SigLIP는 CLIP의 softmax contrastive loss를 쌍별 sigmoid loss로 대체하므로, 코사인 점수가 쌍별 판단에 더 잘 보정되어 있습니다. 두 개의 워크플로우가 전체 모드를 커버합니다: 쌍별 SigLIP 스코어와 제로샷 분류로도 쓰이는 브로드캐스트 랭킹.

## 개요

`image-text-scoring` 태스크는 SigLIP(또는 CLIP) 모델의 forward를 실행하고, 임베딩이 아닌 조밀한 점수 — 코사인 유사도, 선택적 pre-softmax 로짓, 선택적 softmax 확률 — 를 반환합니다. 스코어링 모드는 입력 shape으로 자동 결정됩니다:

- `pairwise` — 이미지 1개 × 캡션 1개 (혹은 N × N). 쌍당 코사인 1개.
- `texts_to_image` — 이미지 1개 × 캡션 N개. 캡션당 코사인 1개; softmax가 캡션을 랭킹.
- `images_to_text` — 이미지 N개 × 캡션 1개. 이미지당 코사인 1개; softmax가 이미지를 랭킹.

길이 불일치(예: 이미지 2개 × 캡션 3개)는 오류가 발생합니다.

## CLIP 대신 SigLIP을 선택하는 이유

- **보정된 쌍별 점수**: SigLIP의 sigmoid loss는 쌍 판단을 배치 내 다른 쌍과 분리하므로, 코사인이 "이 이미지와 이 텍스트가 맞는가?"에 직접 대응됩니다. CLIP처럼 "이 배치에서 최적인가?"가 아닙니다.
- **단일 쌍 임계값이 안정적**: SigLIP 코사인 0 근처가 의미 있는 결정 경계입니다 — 낮은 품질의 쌍은 0 아래, 높은 품질은 0 위로 명확히 갈립니다. 반면 CLIP 코사인은 0 부근에 몰려 softmax 이후에만 분리됩니다.
- **더 높은 해상도에서 학습**: 여기 사용하는 base SigLIP 체크포인트는 256픽셀 입력을 사용하며(`-384` 변형은 384픽셀), CLIP ViT-B/32의 224픽셀보다 작은 개체 인식에 유리합니다.

이미지가 달라도 코사인을 직접 비교해야 하는 CLIPScore 스타일 품질 게이트와 제로샷 분류에는 SigLIP이 더 좋은 기본값입니다. OpenCLIP 체크포인트나 LAION 스타일 학습 레시피 생태계가 필요하면 CLIP을 선택하세요.

## 준비

### 사전 요구사항

- model-compose가 설치되어 PATH에 등록
- SigLIP 실행에 충분한 시스템 리소스 (권장: 8GB+ RAM, GPU 선택)
- `transformers`와 `torch`가 포함된 Python 환경 (자동 관리)

### 환경 설정

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/image-text-scoring/siglip
   ```

2. 추가 환경 설정 불필요 — 모델은 최초 실행 시 자동 다운로드 및 캐시됩니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 1 — SigLIP 스코어 (pairwise):**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "workflow_id": "siglip-score",
       "input": {
         "image": "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
         "text": "a photo of a cat"
       }
     }'
   ```

   **CLI 사용:**
   ```bash
   model-compose run siglip-score --input '{
     "image": "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
     "text": "a photo of a cat"
   }'
   ```

   `{"cosine": 0.12}` 같은 스칼라 코사인을 반환합니다.

3. **워크플로우 2 — 후보 랭킹 (broadcast):**

   이미지 1개 × 캡션 여러 개 (캡션 랭킹):
   ```bash
   model-compose run rank-candidates --input '{
     "image": "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
     "text": [
       "a photo of a cat",
       "a photo of a dog",
       "a photo of a car",
       "a photo of a bowl of fruit"
     ]
   }'
   ```

   캡션별 코사인 리스트와 캡션 축의 softmax 확률을 반환합니다. 가장 높은 softmax 값을 가진 캡션이 모델의 제로샷 라벨입니다.

   이미지 여러 개 × 캡션 1개 (이미지 랭킹) — 같은 워크플로우에서 shape만 뒤집으면 됩니다:
   ```bash
   model-compose run rank-candidates --input '{
     "image": [
       "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
       "https://images.unsplash.com/photo-1518717758536-85ae29035b6d",
       "https://images.unsplash.com/photo-1552053831-71594a27632d"
     ],
     "text": "a photo of a cat"
   }'
   ```

   이미지당 코사인 1개와 이미지 축 softmax를 반환합니다.

   **Web UI 사용:** http://localhost:8081에서 워크플로우를 선택하고 입력값을 넣으면 됩니다.

## 컴포넌트 상세

### Image-Text Scoring 모델 컴포넌트

- **타입**: `image-text-scoring` 태스크를 쓰는 Model 컴포넌트
- **드라이버**: `huggingface`
- **아키텍처**: `siglip`
- **모델**: `google/siglip-base-patch16-256`
- **공유 모델, 두 액션**:
  - `score` — pairwise shape; 스칼라 `cosine` 반환
  - `rank` — broadcast shape; 리스트 `cosine`과 softmax 확률 반환

### 모델 정보: SigLIP Base/16-256

- **개발사**: Google Research
- **백본**: ViT-B/16 이미지 인코더 + 12-layer 텍스트 트랜스포머
- **손실**: Sigmoid 쌍별 (CLIP의 softmax contrastive와 다름)
- **입력 해상도**: 256 × 256
- **라이선스**: Apache-2.0

## 워크플로우 상세

### 워크플로우 1 — "SigLIP 스코어 (pairwise)"

이미지 1개 + 캡션 1개 → 스칼라 코사인.

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|-----|------|
| `image` | image | 예 | 이미지 1개 (URL, 경로, base64) |
| `text` | text | 예 | 캡션 1개 |

#### 출력 포맷

| 필드 | 타입 | 설명 |
|-----|------|-----|
| `cosine` | number | 이미지와 캡션의 코사인 유사도 (−1 ~ 1). |

### 워크플로우 2 — "후보 랭킹 (broadcast)"

한쪽이 다수인 스코어링. 입력 길이로부터 `texts_to_image` 또는 `images_to_text`가 자동 선택됩니다.

#### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|-----|------|
| `image` | image \| image[] | 예 | 이미지 1개 또는 이미지 리스트. |
| `text` | text \| text[] | 예 | 캡션 1개 또는 캡션 리스트. 한쪽이 반드시 길이 1이어야 broadcast; 같은 길이이면 pairwise. |

#### 출력 포맷

| 필드 | 타입 | 설명 |
|-----|------|-----|
| `cosine` | number[] | "다수" 축의 후보당 코사인 1개. |
| `softmax` | number[] | "다수" 축에 대한 softmax 확률; 최고 확률 인덱스가 1위. |

#### 스코어링 모드 매트릭스

| `image` 길이 | `text` 길이 | 모드 | 점수 shape |
|-------------|------------|------|-----------|
| 1 | 1 | `pairwise` | 스칼라 코사인 |
| N | N | `pairwise` | 쌍당 코사인 1개 |
| 1 | N (>1) | `texts_to_image` | 코사인 리스트 + 캡션 축 softmax |
| N (>1) | 1 | `images_to_text` | 코사인 리스트 + 이미지 축 softmax |
| N (>1) | M (>1), N ≠ M | 오류 | — |

## 시스템 요구사항

### 최소 요구사항

- **RAM**: 8GB (권장 16GB+)
- **VRAM**: 선택; 4GB+ GPU 사용 시 배치 스코어링 속도 크게 향상
- **디스크 공간**: SigLIP Base/16-256 체크포인트 ~800MB
- **CPU**: 멀티코어 프로세서 (4코어 이상 권장)
- **인터넷**: 최초 모델 다운로드에 필요

### 성능 참고사항

- 최초 실행 시 모델 다운로드 (~800MB)
- pairwise 워크플로우는 CPU 추론으로 충분; 배치 랭킹은 GPU에서 큰 이득
- 이미지 전처리(256×256 리사이즈)는 CLIP ViT-B/32의 224×224보다 약간 무거움

## 커스터마이징

### 더 큰 SigLIP 체크포인트 사용

지연·VRAM을 희생하고 정확도를 올리려면 더 큰 체크포인트로 교체:

```yaml
components:
  - id: scorer
    type: model
    task: image-text-scoring
    driver: huggingface
    architecture: siglip
    model: google/siglip-large-patch16-384   # 정확도 향상, 속도 저하
```

### SigLIP 2로 전환

SigLIP 2는 동일 아키텍처 계열이라 설정만 바꾸면 됩니다:

```yaml
components:
  - id: scorer
    type: model
    task: image-text-scoring
    driver: huggingface
    architecture: siglip
    model: google/siglip2-base-patch16-256
```

### 제로샷 분류 프롬프트 템플릿

"a photo of a {label}" 템플릿을 쓰면 짧은 라벨만 쓰는 것보다 점수 품질이 크게 향상됩니다. SigLIP은 CLIP보다 템플릿 선택에 다소 덜 민감하지만 같은 가이드가 적용됩니다.

### 원시 로짓 반환

SigLIP 코사인은 CLIP보다 범위가 넓으며, pre-softmax 로짓(코사인 × logit_scale + bias)은 더욱 넓어 임계값 설정에 유리합니다:

```yaml
params:
  return_logit: true
```

## 트러블슈팅

### 자주 발생하는 문제

1. **길이 불일치 오류** — 두 입력 리스트의 길이가 다르고 어느 쪽도 1이 아님. 길이를 맞추거나(pairwise) 한쪽을 단일 요소로 설정하세요.
2. **모델 다운로드 실패** — 인터넷 연결과 디스크 공간을 확인.
3. **예상보다 낮은 코사인** — SigLIP 코사인은 자연 이미지에서 대략 [−0.2, 0.5]이며 0을 결정 경계로 봅니다. CLIP처럼 0 근처 분포가 아니라 이 컷오프를 쓰세요.
4. **넓은 주제에서 Softmax가 평평해 보임** — "a photo of a {label}" 템플릿 사용, 또는 `-384`나 `large` 체크포인트로 전환.

### 성능 최적화

- **GPU**: `device: cuda:0`(Apple Silicon이면 `mps`)로 추론 속도 크게 향상
- **배치 크기**: huggingface 드라이버가 스코어링 job을 자동 배치; 호출을 N번 쪼개지 말고 후보를 한 번에 전달
- **모델 크기**: Base/16-256이 지연시간 친화적 기본값; 최고 정확도에는 `large-patch16-384`

## CLIP과의 비교

| 특성 | SigLIP | CLIP |
|------|--------|------|
| 손실 | Sigmoid (쌍별) | Softmax (contrastive) |
| 원시 코사인 해석성 | 쌍별로 보정됨 | 배치 내 상대적 의미만 |
| 임계값 안정성 | 있음 (0 근처) | 없음 (이미지마다 다름) |
| 적합한 용도 | CLIPScore 스타일 게이트, 이미지 간 점수 비교 | 생태계 호환성, OpenCLIP 체크포인트 |

단일 쌍 품질 게이트와 이미지 간 점수 비교에는 SigLIP이 더 강력한 기본값입니다. 이 저장소의 `clip` 예제는 동일한 API로 CLIP을 쓸 수 있도록 유지됩니다.
