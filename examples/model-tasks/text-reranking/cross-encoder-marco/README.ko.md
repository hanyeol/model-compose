# Text Reranking Model Task 예제 — MS MARCO MiniLM L-6

이 예제는 model-compose의 내장 `text-reranking` 작업과 HuggingFace transformers를 사용하여 경량 `cross-encoder/ms-marco-MiniLM-L-6-v2` 크로스 인코더로 쿼리에 대한 후보 텍스트 목록을 재순위화하는 방법을 보여줍니다.

## 개요

리랭커는 쿼리와 각 후보 텍스트를 함께 읽어 정확한 관련성 점수를 생성합니다 — 바이 인코더의 독립 임베딩 내적보다 훨씬 더 정확합니다. 일반적인 "검색 후 재순위화" 패턴은 다음과 같습니다:

1. 빠른 바이 인코더 또는 BM25로 상위 100개 후보 검색
2. 그 100개를 크로스 인코더로 재순위화하여 실제 상위 5개 또는 10개 도출
3. 재순위화된 컨텍스트를 LLM에 투입

### MS MARCO MiniLM L-6 v2 정보

- **개발자**: UKP Lab / sentence-transformers 팀
- **아키텍처**: MiniLM 크로스 인코더 (~22M 매개변수, 6 레이어)
- **학습 데이터**: MS MARCO passage ranking 데이터셋
- **언어**: 영어 (단일 언어)
- **최대 입력 길이**: (쿼리 + 텍스트) 쌍당 512 토큰
- **라이선스**: Apache 2.0
- **강점**: 초경량 (~90MB), CPU에서 빠름, 영어 패시지 랭킹에서 검증된 성능

## 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- ~4GB RAM (CPU로 충분; 이 크기에서는 GPU 불필요)
- 디스크 공간: 모델 가중치용 ~90MB
- 일회성 모델 다운로드를 위한 인터넷 연결

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **API 호출:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "query": "What is the capital of France?",
         "texts": [
           "Paris is the capital and most populous city of France.",
           "Berlin is the capital of Germany.",
           "The Eiffel Tower is located in Paris.",
           "Tokyo is the capital of Japan."
         ],
         "top_k": 2
       }
     }'
   ```

3. **Web UI:** http://localhost:8081을 열고 쿼리, 텍스트, `top_k`를 입력합니다.

4. **CLI:**
   ```bash
   model-compose run --input '{"query": "...", "texts": ["..."], "top_k": 3}'
   ```

## 컴포넌트 세부사항

- **유형**: `text-reranking` 작업을 사용하는 Model 컴포넌트
- **드라이버**: `huggingface`
- **모델**: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- **동시성**: `max_concurrent_count: 1` (소형 모델이므로 순차 실행이 간단하고 충분)

### 입력 매개변수

| 매개변수 | 유형 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `query` | text | 예 | - | 후보 텍스트 점수화 기준이 되는 쿼리 |
| `texts` | text[] | 예 | - | 재순위화할 후보 텍스트 |
| `top_k` | integer | 아니오 | 5 | 반환할 상위 점수 결과 수 |

### 출력

워크플로우는 `ranked`를 `{ "index": int, "score": float }` 객체의 배열로 반환하며, 점수 내림차순으로 정렬됩니다. `index`는 입력 `texts` 배열의 위치를 가리키므로, 이를 기준으로 조인하여 원본 페이로드를 복원할 수 있습니다.

## 문제 해결

1. **비영어 쿼리에서 품질 저하**: 이 모델은 영어 전용 — 다국어 재순위화에는 `bge-reranker-v2-m3`, `jina-reranker-v2-base-multilingual`, `Qwen3-Reranker-0.6B` 사용.
2. **512 토큰 초과 텍스트**: 모델 컨텍스트는 (쿼리, 텍스트) 쌍당 512 토큰; 더 긴 입력은 잘리므로 긴 패시지는 사전 청킹 고려.
3. **모델 다운로드 실패**: 인터넷 연결 및 ~100MB 여유 공간 확인.
4. **점수 범위 혼동**: MS MARCO 점수는 원시 로짓(0-1 확률 아님) — 절대값이 아닌 상대적으로 비교.
