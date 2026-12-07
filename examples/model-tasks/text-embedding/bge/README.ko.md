# BGE 텍스트 임베딩 예제

이 예제는 BAAI의 BGE(BAAI General Embedding) 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. BGE 임베딩은 영어 검색에 최적화되어 있으며 MTEB 벤치마크에서 꾸준히 상위권을 차지합니다.

## 사전 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- 임베딩 모델 실행을 위한 충분한 시스템 리소스 (권장: 4GB+ RAM)
- 최초 모델 다운로드를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로우 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Machine learning is transforming technology"}}'
   ```

   **웹 UI 사용:**
   - 웹 UI 열기: http://localhost:8081
   - 입력 매개변수 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"text": "Machine learning is transforming technology"}'
   ```

## 컴포넌트 세부사항

- **계열**: BGE (BAAI General Embedding)
- **저장소**: [BAAI/bge-base-en-v1.5](https://huggingface.co/BAAI/bge-base-en-v1.5)
- **출력 차원**: 768
- **최대 시퀀스 길이**: 512 토큰
- **언어**: 영어 (다국어 변형 모델도 제공됨)
- **라이선스**: MIT

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 768개 부동소수점 숫자 배열 |

## 활용 팁

BGE에서 최상의 검색 품질을 얻으려면 모델 카드에서 권장하는 지시 문자열(예: `Represent this sentence for searching relevant passages: `)을 쿼리 앞에 붙이세요. 지문(passage)에는 접두사 없이 그대로 임베딩해야 합니다.

## 문제 해결

- **메모리 부족**: `BAAI/bge-small-en-v1.5` 같은 더 작은 변형 모델로 교체하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~430MB) 및 로딩에 1분 정도 걸릴 수 있으며, 이후 실행은 캐시를 재사용합니다.
- **유사도 점수가 일정하지 않음**: 파이프라인 전반에서 쿼리와 지문이 동일한 접두사 규칙을 사용하는지 확인하세요.
