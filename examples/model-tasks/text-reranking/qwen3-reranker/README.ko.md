# Text Reranking Model Task 예제 — Qwen3 Reranker

이 예제는 model-compose의 내장 `text-reranking` 작업과 HuggingFace transformers를 사용하여 Alibaba의 `Qwen3-Reranker-0.6B` 크로스 인코더 모델로 쿼리에 대한 후보 텍스트 목록을 재순위화하는 방법을 보여줍니다.

## 개요

리랭커는 쿼리와 각 후보 텍스트를 함께 읽어 정확한 관련성 점수를 생성합니다 — 바이 인코더의 독립 임베딩 내적보다 훨씬 더 정확합니다. 일반적인 "검색 후 재순위화" 패턴은 다음과 같습니다:

1. 빠른 바이 인코더 또는 BM25로 상위 100개 후보 검색
2. 그 100개를 크로스 인코더로 재순위화하여 실제 상위 5개 또는 10개 도출
3. 재순위화된 컨텍스트를 LLM에 투입

### Qwen3-Reranker-0.6B 정보

- **개발자**: Alibaba (Qwen 팀)
- **아키텍처**: Qwen3 기반 크로스 인코더 (0.6B 매개변수)
- **언어**: 다국어 (100개 이상), 영어 및 중국어에서 우수한 성능
- **라이선스**: Apache 2.0
- **강점**: 최신 디코더 스타일 아키텍처, MTEB/BEIR 재순위화 벤치마크에서 강력, 0.6B의 컴팩트한 크기

## 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- ~8GB RAM (GPU 선택이지만 권장)
- 디스크 공간: 모델 가중치용 ~1.5GB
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
- **모델**: `Qwen/Qwen3-Reranker-0.6B`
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
2. **모델 다운로드 실패**: 인터넷 연결 및 ~1.5GB 여유 공간 확인.
3. **느린 추론**: `device: cuda:0` (또는 Apple Silicon의 경우 `mps`)으로 GPU 활성화.
4. **예상치 못한 텍스트 잘림**: Qwen3-Reranker는 긴 컨텍스트를 지원하므로, 구절이 잘리면 `max_input_length`를 늘리세요.
