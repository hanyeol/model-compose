# Snowflake Arctic Embed 예제

이 예제는 Snowflake의 Arctic Embed 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. v2.0 시리즈는 다국어를 지원하며, 엔터프라이즈 검색 환경에 맞춰 높은 정확도와 효율적인 추론을 함께 제공합니다.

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

- **계열**: Snowflake Arctic Embed
- **저장소**: [Snowflake/snowflake-arctic-embed-m-v2.0](https://huggingface.co/Snowflake/snowflake-arctic-embed-m-v2.0)
- **출력 차원**: 768
- **최대 시퀀스 길이**: 8,192 토큰
- **언어**: 다국어 (100개 이상)
- **라이선스**: Apache 2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 768개 부동소수점 숫자 배열 |

## 활용 팁

Arctic Embed v2.0은 검색 용도로 사용할 때 쿼리에 짧은 지시문 접두사를 붙일 것을 권장합니다(모델 카드 참고). 문서는 접두사 없이 그대로 임베딩합니다. `m` 크기는 품질과 지연시간의 균형이 좋으며, 더 높은 정확도가 필요하면 `l` 변형을 사용할 수 있습니다.

## 문제 해결

- **메모리 부족**: 더 작은 변형인 `Snowflake/snowflake-arctic-embed-s`로 교체하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~550MB) 및 로딩에 1분 정도 걸릴 수 있습니다.
- **검색 결과가 일관되지 않음**: 쿼리에만 지시문을 일관되게 적용하고, 문서에는 지시문 없이 임베딩하는지 확인하세요.
