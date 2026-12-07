# 텍스트 재랭킹 예제 (GTE Reranker ModernBERT Base)

이 예제는 Alibaba의 GTE Reranker ModernBERT Base를 사용해 로컬에서 쿼리에 대한 후보 텍스트를 재랭킹합니다. ModernBERT 백본 기반의 크로스-인코더로, 대형 다국어 재랭커보다 빠른 지연 시간으로 RAG와 검색 파이프라인에 적합한 긴 컨텍스트 재랭킹을 제공합니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- base 크기 크로스-인코더 실행에 충분한 자원 (권장: 4GB 이상 RAM, GPU 선택)
- 최초 모델 다운로드(~600MB)를 위한 인터넷 연결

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

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 쿼리, 후보 텍스트, `top_k` 입력
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "query": "What is the capital of France?",
     "texts": ["Paris is the capital of France.", "Berlin is the capital of Germany."],
     "top_k": 2
   }'
   ```

## 컴포넌트 설명

- **모델**: [Alibaba-NLP/gte-reranker-modernbert-base](https://huggingface.co/Alibaba-NLP/gte-reranker-modernbert-base)
- **패밀리**: ModernBERT 인코더 기반 GTE 재랭커 (크로스-인코더)
- **파라미터**: ~150M
- **최대 입력 길이**: 8192 토큰 (ModernBERT로 긴 컨텍스트 지원)
- **언어**: 주로 영어 (ModernBERT는 영어 중심)
- **활용**: RAG 리트리버 2차 재랭킹, 검색 결과 정제, 쌍별 관련도 스코어링
- **라이선스**: Apache-2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `ranked` | object[] | 관련도 내림차순으로 정렬된 상위 K개 `{index, score}` |

`index`는 입력 `texts` 배열의 위치를 가리킵니다. 문서 메타데이터를 복원하려면 이 값으로 조인하세요.

## 팁

- **BGE Reranker v2 m3와 비교**: GTE / ModernBERT는 쌍당 처리 시간이 더 짧고 특히 CPU에서 빠르며 영어에서 강점을 보입니다. 다국어 지원이 필요하면 `BAAI/bge-reranker-v2-m3`를 고르세요.
- **청킹 없이 긴 컨텍스트**: ModernBERT의 8k 컨텍스트 덕분에 BERT 세대의 512 토큰 절단 없이 상당히 긴 패시지를 그대로 재랭킹할 수 있습니다.
- **파이프라인 배치**: 빠른 bi-encoder나 BM25로 상위 100개를 먼저 검색한 뒤, 그 100개에 대해서만 재랭커를 실행하세요. 전체 코퍼스에 적용하지 않습니다.
- **대체 모델**:
  - `Alibaba-NLP/gte-reranker-modernbert-large` — 더 크고 정확 (사용 가능한 경우)
  - `BAAI/bge-reranker-base` / `bge-reranker-v2-m3` — 다국어 옵션
  - `cross-encoder/ms-marco-MiniLM-L-6-v2` — 초경량, 영어 전용

## 문제 해결

- **점수들이 모두 매우 비슷함**: 크로스-인코더 점수는 정규화되지 않은 로짓입니다. 절댓값은 확률이 아니므로 상대 순위만 비교하세요.
- **긴 패시지에서 느림**: ModernBERT의 어텐션은 시퀀스 길이에 따라 여전히 커집니다. 입력을 자르거나 CPU에서는 요청당 쌍 수를 줄이세요.
- **인덱스 범위 초과**: `top_k`가 `len(texts)`를 넘지 않도록 하세요. 재랭커는 최대 `len(texts)`개 항목만 반환합니다.
