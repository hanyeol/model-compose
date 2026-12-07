# Jina Embeddings 예제

이 예제는 Jina AI의 `jina-embeddings-v2-base-en` 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. v2 base 모델은 ALiBi 어텐션이 적용된 BERT 백본을 사용하여 최대 8,192 토큰의 긴 입력을 처리할 수 있습니다.

## 사전 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- 임베딩 모델 실행을 위한 충분한 시스템 리소스 (권장: 4GB+ RAM)
- 최초 모델 다운로드를 위한 인터넷 연결
- 모델이 커스텀 모델링 코드를 포함하므로 `model-compose.yml`에서 `trust_remote_code`가 활성화되어 있어야 합니다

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

- **계열**: Jina Embeddings
- **저장소**: [jinaai/jina-embeddings-v2-base-en](https://huggingface.co/jinaai/jina-embeddings-v2-base-en)
- **출력 차원**: 768
- **최대 시퀀스 길이**: 8,192 토큰
- **언어**: 영어 (다국어 및 코드 변형 모델 제공)
- **라이선스**: Apache 2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 768개 부동소수점 숫자 배열 |

## 활용 팁

Jina Embeddings v2는 지시문 접두사가 필요하지 않으며, 쿼리와 문서를 동일한 방식으로 임베딩합니다. 8K 컨텍스트 윈도우 덕분에 긴 문서 검색 시 더 적은 수의 큰 청크로 나눌 수 있어 유용합니다.

## 문제 해결

- **다운로드 시 trust_remote_code 필요**: 이 예제는 이미 `trust_remote_code: true`를 설정합니다.
- **메모리 부족**: 더 작은 `jinaai/jina-embeddings-v2-small-en`로 교체하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~550MB) 및 로딩에 1분 정도 걸릴 수 있습니다.
