# IBM Granite 임베딩 예제

이 예제는 IBM의 `granite-embedding-english-r2` 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. Granite Embedding 패밀리는 엔터프라이즈 환경을 위해 설계되었으며, 관대한 라이선스와 안전성·신뢰성을 중시합니다.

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

- **계열**: IBM Granite Embedding
- **저장소**: [ibm-granite/granite-embedding-english-r2](https://huggingface.co/ibm-granite/granite-embedding-english-r2)
- **출력 차원**: 768
- **최대 시퀀스 길이**: 8,192 토큰
- **언어**: 영어
- **라이선스**: Apache 2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 768개 부동소수점 숫자 배열 |

## 활용 팁

Granite Embedding은 지시문 접두사가 필요하지 않으며, 쿼리와 문서를 동일한 방식으로 임베딩합니다. IBM은 엔터프라이즈 데이터 규정 준수를 고려해 Granite 패밀리를 학습시키기 때문에 규제 산업 환경에서 자주 선택됩니다.

## 문제 해결

- **메모리 부족**: 더 작은 변형인 `ibm-granite/granite-embedding-small-english-r2`를 고려하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~500MB) 및 로딩에 1분 정도 걸릴 수 있으며, 이후 실행은 캐시를 재사용합니다.
- **검색 품질이 낮음**: 쿼리와 문서를 동일한 방식으로 임베딩하고, 정규화된 벡터에 대해 유사도를 계산하는지 확인하세요.
