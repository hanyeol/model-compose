# Text Reranking Model Task 예제 — Jina Reranker v2 다국어

이 예제는 model-compose의 내장 `text-reranking` 작업과 HuggingFace transformers를 사용하여 Jina AI의 `jina-reranker-v2-base-multilingual` 크로스 인코더로 쿼리에 대한 후보 텍스트 목록을 재순위화하는 방법을 보여줍니다.

## 개요

리랭커는 쿼리와 각 후보 텍스트를 함께 읽어 정확한 관련성 점수를 생성합니다 — 바이 인코더의 독립 임베딩 내적보다 훨씬 더 정확합니다. 일반적인 "검색 후 재순위화" 패턴은 다음과 같습니다:

1. 빠른 바이 인코더 또는 BM25로 상위 100개 후보 검색
2. 그 100개를 크로스 인코더로 재순위화하여 실제 상위 5개 또는 10개 도출
3. 재순위화된 컨텍스트를 LLM에 투입

### Jina Reranker v2 다국어 정보

- **개발자**: Jina AI
- **아키텍처**: XLM-RoBERTa 기반 크로스 인코더 (~278M 매개변수)
- **언어**: 100개 이상의 언어, 강력한 교차 언어 검색
- **최대 입력 길이**: (쿼리 + 텍스트) 쌍당 1024 토큰
- **라이선스**: CC-BY-NC-4.0 (연구 / 비상업용; 상업용 라이선스는 Jina에서 별도 구매)
- **강점**: 빠르고 가벼움, 뛰어난 다국어 품질, flash-attention 호환

## 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- ~8GB RAM (GPU 선택이지만 권장)
- 디스크 공간: 모델 가중치용 ~1.1GB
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
- **모델**: `jinaai/jina-reranker-v2-base-multilingual`
- **동시성**: GPU 메모리 제한을 위해 `max_concurrent_count: 1`

### 입력 매개변수

| 매개변수 | 유형 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `query` | text | 예 | - | 후보 텍스트 점수화 기준이 되는 쿼리 |
| `texts` | text[] | 예 | - | 재순위화할 후보 텍스트 |
| `top_k` | integer | 아니오 | 5 | 반환할 상위 점수 결과 수 |

### 출력

워크플로우는 `ranked`를 `{ "index": int, "score": float }` 객체의 배열로 반환하며, 점수 내림차순으로 정렬됩니다. `index`는 입력 `texts` 배열의 위치를 가리키므로, 이를 기준으로 조인하여 원본 페이로드를 복원할 수 있습니다.

## 문제 해결

1. **메모리 부족**: `batch_size`를 낮추거나 `max_input_length`로 긴 텍스트 자르기.
2. **모델 다운로드 실패**: 인터넷 연결 및 ~1.1GB 여유 공간 확인.
3. **느린 추론**: `device: cuda:0` (또는 Apple Silicon의 경우 `mps`)으로 GPU 활성화.
4. **1024 토큰 초과 텍스트**: 모델의 기본 컨텍스트는 (쿼리, 텍스트) 쌍당 1024 토큰이며, 더 긴 입력은 잘립니다.
5. **라이선스 확인**: Jina Reranker v2는 CC-BY-NC-4.0 — 프로덕션 사용 전에 Jina AI로부터 상업용 라이선스 취득 필요.
