# Nomic Embed Text 예제

이 예제는 Nomic AI의 `nomic-embed-text-v1.5` 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. v1.5 버전은 Matryoshka 표현 학습을 사용하여 재학습 없이도 더 작은 차원으로 출력을 축소할 수 있습니다.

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
     -d '{"input": {"text": "search_query: Machine learning is transforming technology"}}'
   ```

   **웹 UI 사용:**
   - 웹 UI 열기: http://localhost:8081
   - 입력 매개변수 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"text": "search_query: Machine learning is transforming technology"}'
   ```

## 컴포넌트 세부사항

- **계열**: Nomic Embed
- **저장소**: [nomic-ai/nomic-embed-text-v1.5](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5)
- **출력 차원**: 768 (Matryoshka를 사용해 512/256/128/64로 축소 가능)
- **최대 시퀀스 길이**: 8,192 토큰
- **언어**: 영어
- **라이선스**: Apache 2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 768개 부동소수점 숫자 배열 |

## 활용 팁

Nomic Embed는 작업별 접두사가 **필수**입니다. 검색 쿼리에는 `search_query: `, 문서에는 `search_document: `, 분류 입력에는 `classification: `, 클러스터링에는 `clustering: `를 사용하세요. 접두사가 어긋나면 품질이 떨어집니다.

## 문제 해결

- **다운로드 시 trust_remote_code 필요**: 이 예제는 이미 `trust_remote_code: true`를 설정합니다.
- **메모리 부족**: Matryoshka의 더 작은 차원으로 임베딩을 축소하세요.
- **검색 품질이 낮음**: 모든 입력에 올바른 작업 접두사가 붙어 있는지 확인하세요.
