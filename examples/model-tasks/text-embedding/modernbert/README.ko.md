# ModernBERT 텍스트 임베딩 예제

이 예제는 Answer.AI의 ModernBERT base 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. ModernBERT는 로터리 위치 임베딩, GeGLU 활성화, 8K 컨텍스트 윈도우를 도입한 현대화된 BERT 아키텍처로, 임베딩 및 분류 작업을 위한 강력한 백본으로 사용됩니다.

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

- **계열**: ModernBERT (Answer.AI)
- **저장소**: [answerdotai/ModernBERT-base](https://huggingface.co/answerdotai/ModernBERT-base)
- **출력 차원**: 768
- **최대 시퀀스 길이**: 8,192 토큰
- **언어**: 영어
- **라이선스**: Apache 2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 768개 부동소수점 숫자 배열 |

## 활용 팁

ModernBERT-base는 사전 학습된 백본일 뿐, 검색용으로 파인튜닝된 임베딩 모델은 아닙니다. 평균 풀링된 출력은 일반적인 의미 유사도에 쓸 수 있지만, 최상의 검색 품질을 원한다면 ModernBERT 기반으로 검색용 파인튜닝된 체크포인트(HuggingFace Hub에 다수의 커뮤니티 변형 존재)를 고려하세요.

## 문제 해결

- **메모리 부족**: 입력 길이를 줄이거나 `max_concurrent_count: 1`(이미 기본값)을 유지하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~550MB) 및 로딩에 1분 정도 걸릴 수 있습니다.
- **검색 품질이 기대보다 낮음**: 검색 전용 파인튜닝된 ModernBERT 임베딩 체크포인트로 교체하세요.
