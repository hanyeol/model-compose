# 텍스트 임베딩 예제 (SFR-Embedding-Mistral)

이 예제는 Salesforce의 SFR-Embedding-Mistral를 사용해 로컬에서 텍스트 임베딩을 생성합니다. Mistral-7B 기반으로 고품질 검색과 시맨틱 서치에 맞게 파인튜닝된 모델이며, MTEB 영어 검색 리더보드에서 꾸준히 최상위권을 유지합니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- **16GB 이상 VRAM을 가진 GPU 강력 권장** (SFR-Embedding-Mistral은 7B 모델); CPU 추론은 가능하지만 매우 느림
- 시스템 RAM: CPU 실행 시 32GB 이상 권장
- 최초 모델 다운로드(~14GB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Machine learning is transforming technology"}}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 텍스트 입력
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"text": "Machine learning is transforming technology"}'
   ```

## 컴포넌트 설명

- **모델**: [Salesforce/SFR-Embedding-Mistral](https://huggingface.co/Salesforce/SFR-Embedding-Mistral)
- **패밀리**: Mistral-7B 백본 + sentence-transformers mean-pooling 헤드
- **파라미터**: ~7B (일반 sentence-transformer 인코더보다 훨씬 무거움)
- **출력 차원**: 4096
- **최대 시퀀스 길이**: 32,768 토큰
- **활용**: 고정확도 시맨틱 서치, RAG용 밀집 검색, 클러스터링, 재랭킹 피처
- **라이선스**: CC-BY-NC-4.0 (연구 / 비상업적 사용 한정 — 프로덕션 사용 전 반드시 확인)

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 4096차원 부동소수점 배열 |

## 팁

- **왜 7B 임베딩 모델인가**: SFR-Embedding-Mistral은 연산량과 품질을 맞바꾸는 모델입니다. MiniLM급 인코더보다 훨씬 비싸지만 MTEB 검색 성능은 최상위권입니다. 검색 품질이 병목일 때 사용하세요.
- **VRAM 예산**: fp16 기준 약 14GB가 필요합니다. A10, L4, RTX 4090, 넉넉한 통합 메모리를 가진 Apple Silicon이 적절한 대상입니다. 더 작은 GPU에 올리려면 양자화(int8 / int4)가 필요합니다.
- **정규화**: 다운스트림 유사도는 보통 L2 정규화 벡터를 가정합니다. 벡터 스토어가 자동으로 정규화하지 않는다면 인덱싱 / 쿼리 시점에 직접 정규화하세요.
- **경량 대안**:
  - `BAAI/bge-small-en-v1.5` — ~33M 파라미터, 384차원, 매우 빠름
  - `BAAI/bge-base-en-v1.5` — 110M, 768차원, 견고한 베이스라인
  - `sentence-transformers/all-mpnet-base-v2` — 110M, 768차원, 고전적 선택

## 문제 해결

- **메모리 부족**: 더 작은 임베딩 모델로 전환하거나 SFR-Embedding-Mistral을 8-bit / 4-bit로 로드하세요.
- **첫 요청이 매우 느림**: 최초 가중치 다운로드(~14GB)와 모델 로드에 수 분 소요. 이후 요청은 캐시를 재사용합니다.
- **라이선스 우려**: SFR-Embedding-Mistral은 CC-BY-NC-4.0 입니다. 상업적 사용이 필요하면 BGE나 E5 같은 허용적 라이선스 모델을 선택하세요.
