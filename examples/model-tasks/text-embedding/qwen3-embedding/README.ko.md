# Qwen3 임베딩 예제

이 예제는 알리바바의 Qwen3-Embedding 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. Qwen3-Embedding은 다국어를 지원하는 지시문(instruction) 기반 임베딩 모델 패밀리로, 검색·분류·클러스터링 등 다양한 작업에 사용할 수 있습니다.

## 사전 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- 임베딩 모델 실행을 위한 충분한 시스템 리소스 (권장: 8GB+ RAM)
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

- **계열**: Qwen3-Embedding
- **저장소**: [Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B)
- **출력 차원**: 1024 (Matryoshka 표현으로 조정 가능)
- **최대 시퀀스 길이**: 32,768 토큰
- **언어**: 100개 이상 (다국어)
- **라이선스**: Apache 2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 부동소수점 숫자 배열 |

## 활용 팁

Qwen3-Embedding은 지시문을 인식하는 모델입니다. 검색 용도로 사용할 때는 쿼리 앞에 `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery: ` 같은 지시문을 붙이고, 문서는 지시문 없이 임베딩하세요. 0.6B 체크포인트는 품질과 자원 소비의 균형이 좋은 선택이며, 4B/8B 대형 모델도 제공됩니다.

## 문제 해결

- **메모리 부족**: `max_concurrent_count`를 낮추거나 더 작은 dtype 또는 변형 모델로 교체하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~1.2GB) 및 로딩에 몇 분이 걸릴 수 있습니다.
- **검색 품질이 낮음**: 쿼리에만 지시문 접두사가 붙어 있고, 문서에는 붙어 있지 않은지 확인하세요.
