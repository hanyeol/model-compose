# E5 텍스트 임베딩 예제

이 예제는 마이크로소프트의 E5(EmbEddings from bidirectional Encoder representations) 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. E5는 대규모 웹 코퍼스에서 약지도 대조 학습 방식으로 훈련되어 검색 작업에서 뛰어난 성능을 보입니다.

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
     -d '{"input": {"text": "query: Machine learning is transforming technology"}}'
   ```

   **웹 UI 사용:**
   - 웹 UI 열기: http://localhost:8081
   - 입력 매개변수 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"text": "query: Machine learning is transforming technology"}'
   ```

## 컴포넌트 세부사항

- **계열**: E5 (Microsoft)
- **저장소**: [intfloat/e5-base-v2](https://huggingface.co/intfloat/e5-base-v2)
- **출력 차원**: 768
- **최대 시퀀스 길이**: 512 토큰
- **언어**: 영어 (다국어 변형 모델 `intfloat/multilingual-e5-base` 제공)
- **라이선스**: MIT

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 768개 부동소수점 숫자 배열 |

## 활용 팁

E5는 입력 접두사가 **필수**입니다. 임베딩 전에 쿼리에는 `query: `를, 문서에는 `passage: `를 붙여야 하며, 접두사를 생략하면 검색 품질이 눈에 띄게 떨어집니다. 접두사 규칙은 동일한 채 더 작은 `e5-small-v2`, 더 큰 `e5-large-v2` 변형 모델도 제공됩니다.

## 문제 해결

- **검색 품질이 낮음**: 모든 입력이 `query: ` 또는 `passage: ` 접두사와 함께 들어가는지 확인하세요.
- **메모리 부족**: 더 가벼운 `intfloat/e5-small-v2`로 교체하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~440MB) 및 로딩에 1분 정도 걸릴 수 있습니다.
