# GTE 텍스트 임베딩 예제

이 예제는 알리바바 DAMO 아카데미의 GTE(General Text Embeddings) 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. GTE는 다양한 텍스트 쌍으로 학습되어 검색·클러스터링·의미 유사도 등 폭넓은 작업에서 안정적인 성능을 보입니다.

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

- **계열**: GTE (General Text Embeddings)
- **저장소**: [thenlper/gte-base](https://huggingface.co/thenlper/gte-base)
- **출력 차원**: 768
- **최대 시퀀스 길이**: 512 토큰
- **언어**: 영어 (다국어 변형 모델도 제공됨)
- **라이선스**: MIT

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 768개 부동소수점 숫자 배열 |

## 활용 팁

GTE는 지시문 접두사가 필요하지 않으며, 쿼리와 문서를 동일한 방식으로 임베딩합니다. 비대칭 검색에는 정규화된 임베딩에 코사인 유사도를 사용하는 것만으로도 충분히 좋은 결과를 얻을 수 있습니다. 품질과 지연시간의 균형이 필요한 경우 더 작은 `gte-small` 또는 더 큰 `gte-large` 체크포인트를 사용할 수 있습니다.

## 문제 해결

- **메모리 부족**: 더 가벼운 `thenlper/gte-small`로 교체하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~430MB) 및 로딩에 1분 정도 걸릴 수 있으며, 이후 실행은 캐시를 재사용합니다.
- **유사도 점수가 낮음**: 코사인 유사도 계산 전 임베딩이 정규화되어 있는지 확인하세요.
