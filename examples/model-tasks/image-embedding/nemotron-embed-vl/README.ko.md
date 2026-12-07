# 이미지 임베딩 예제 (Llama Nemotron Embed VL 1B v2)

이 예제는 NVIDIA의 Llama Nemotron Embed VL 1B v2를 사용해 로컬에서 이미지 임베딩을 생성합니다. Llama Nemotron 계열을 기반으로 한 소형 멀티모달 임베딩 모델로, 교차 모달 검색과 멀티모달 RAG를 위한 이미지 / 텍스트 공유 임베딩을 생성하도록 설계되었습니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- 1B 멀티모달 임베딩 모델 실행에 충분한 자원 (권장: 8GB 이상 RAM, 합리적 지연을 위해 4GB 이상 VRAM GPU)
- 최초 모델 다운로드(~2GB)를 위한 인터넷 연결

> Nemotron Embed VL 리포지토리는 멀티모달 파이프라인 로딩에 필요한 커스텀 모델링 코드를 포함하므로 이 예제는 `trust_remote_code: true`를 설정합니다.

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

- **모델**: [nvidia/llama-nemotron-embed-vl-1b-v2](https://huggingface.co/nvidia/llama-nemotron-embed-vl-1b-v2)
- **패밀리**: Llama Nemotron Embed VL (멀티모달 임베딩 모델)
- **아키텍처**: `architecture: auto`로 자동 해석; 리포지토리는 `trust_remote_code: true` 필요
- **파라미터**: ~1B
- **활용**: 교차 모달(이미지 <-> 텍스트) 검색, 멀티모달 RAG 인덱싱, 공유 임베딩 공간에서의 시각 유사도 탐색
- **라이선스**: HuggingFace 모델 카드 참조 (NVIDIA Open Model License / 상업 사용 전 확인 필요)

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 멀티모달 임베딩 벡터 (`normalize: true`일 때 L2 정규화) |

## 팁

- **왜 멀티모달 임베딩 모델인가**: DINOv2(비전 전용)나 순수 텍스트 인코더와 달리, Nemotron Embed VL은 이미지와 텍스트를 공유 공간에 투영합니다. 텍스트 쿼리로 이미지 컬렉션을 검색하고 그 반대도 가능합니다.
- **텍스트 인코더와의 페어링**: 텍스트 쿼리는 다른 모델이 아닌 반드시 동일한 Nemotron Embed VL 파이프라인(텍스트 쪽)으로 임베딩하세요. 그래야 두 공간이 정렬됩니다.
- **trust_remote_code**: 리포지토리가 커스텀 모델링 클래스를 제공하므로 `trust_remote_code: true`가 필요합니다. 신뢰할 수 있는 리포에만 활성화하세요.
- **풀링 / 정규화**: `pooling: cls`와 `normalize: true`는 검색의 표준 기본값입니다. 패치 토큰 평균 풀링은 밀집 태스크에 도움이 될 수 있지만 인덱스와 쿼리에 동일하게 적용해야 합니다.
- **대체 모델**:
  - `openai/clip-vit-base-patch32` / `large` — 고전 CLIP, 널리 연구됨
  - `google/siglip-base-patch16-224` — 더 강한 SigLIP 대안
  - `facebook/dinov2-base` — 비전 전용, 텍스트 정렬 없음

## 문제 해결

- **`trust_remote_code` 프롬프트 또는 오류**: 리포지토리가 커스텀 코드 실행을 요구합니다. 활성화 전 신뢰 여부를 확인하세요.
- **이미지 / 텍스트 유사도 불일치**: 두 모달리티 모두 동일한 모델의 이미지 및 텍스트 파이프라인을 거쳐야 합니다. CLIP이나 다른 임베더와 혼용하면 벡터 공간이 공유되지 않습니다.
- **첫 요청이 느림**: 최초 가중치 다운로드(~2GB)와 모델 로드에 1분 미만. 이후 실행은 캐시를 재사용합니다.
