# 이미지 임베딩 예제 (DINOv2 ViT-B/14)

이 예제는 Meta AI의 DINOv2 ViT-B/14를 사용해 로컬에서 이미지 임베딩을 생성합니다. DINOv2는 자기지도 비전 백본으로, 텍스트 정렬 없이도 검색, 클러스터링, 세그멘테이션 프로빙, 깊이 추정 등 다양한 다운스트림에서 강력한 특징을 제공합니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- DINOv2 base 실행에 충분한 자원 (권장: 4GB 이상 RAM, GPU 선택)
- 최초 모델 다운로드(~350MB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg"}'
   ```

## 컴포넌트 설명

- **모델**: [facebook/dinov2-base](https://huggingface.co/facebook/dinov2-base)
- **아키텍처**: `dinov2` (ViT-B/14, LVD-142M에서 자기지도 디스틸레이션)
- **파라미터**: ~86M
- **출력 차원**: 768 (CLS 토큰 임베딩)
- **입력 해상도**: 224x224 (자동 리사이즈 / 센터 크롭)
- **라이선스**: Apache-2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 기본 L2 정규화된 768차원 부동소수점 배열 |

## 팁

- **DINOv2 vs CLIP**: DINOv2는 텍스트 타워가 없습니다. 순수 시각 유사도(근접 중복 검색, 시각 클러스터링, 스타일 매칭)에 사용하세요. 이미지-텍스트 교차 검색에는 자매 예제 CLIP / SigLIP을 사용하세요.
- **풀링 선택**:
  - `cls` — CLS 토큰은 강력한 전역 디스크립터 (기본값)
  - `mean` / `max` — 패치 토큰 전반을 집계해 더 밀도 있는 표현
- **더 큰 변형**:
  - `facebook/dinov2-small` — 384차원, 21M, 빠름
  - `facebook/dinov2-large` — 1024차원, 300M, 최고 품질
  - `facebook/dinov2-giant` — 1536차원, 1.1B
- **해상도**: DINOv2는 유연한 입력 크기를 허용합니다. 224~518픽셀의 정사각에 가까운 이미지가 패치 정렬에 적합합니다.

## 문제 해결

- **시각적으로 동일한 이미지 간 유사도가 낮음**: 두 입력이 동일한 전처리/풀링을 거쳤는지 확인하세요. `cls`와 `mean` 벡터를 섞으면 비교가 깨집니다.
- **첫 요청이 느림**: 최초 가중치 다운로드(~350MB)와 로드에 1분 미만. 이후 실행은 캐시를 재사용합니다.
- **이미지-텍스트 검색을 시도 중**: DINOv2는 텍스트와 정렬할 수 없습니다. 해당 용도에는 CLIP 또는 SigLIP 임베딩을 사용하세요.
