# Stella 텍스트 임베딩 예제

이 예제는 NovaSearch의 Stella 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. Stella는 증류된 Transformer 백본을 기반으로 하는 강력한 영어 임베딩 모델로, MTEB 검색 및 분류 태스크에서 꾸준히 좋은 성능을 보입니다.

## 사전 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- 임베딩 모델 실행을 위한 충분한 시스템 리소스 (권장: 8GB+ RAM)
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

- **계열**: Stella (NovaSearch)
- **저장소**: [NovaSearch/stella_en_400M_v5](https://huggingface.co/NovaSearch/stella_en_400M_v5)
- **출력 차원**: 1024 (Matryoshka 방식으로 256/512/768로 축소 가능)
- **최대 시퀀스 길이**: 8,192 토큰
- **언어**: 영어
- **라이선스**: MIT

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 부동소수점 숫자 배열 |

## 활용 팁

Stella는 지시문 기반 인코딩을 지원합니다. 검색 용도로 사용할 때는 모델 카드에서 권장하는 검색 프롬프트를 쿼리에만 적용하세요. Matryoshka 구조 덕분에 재학습 없이 저장용으로 벡터 차원을 자유롭게 축소할 수 있습니다.

## 문제 해결

- **다운로드 시 trust_remote_code 필요**: 이 예제는 이미 `trust_remote_code: true`를 설정합니다. Stella의 커스텀 모델링 파일을 로드하려면 활성화 상태를 유지하세요.
- **메모리 부족**: `max_concurrent_count`를 낮추거나, 더 작은 dtype 또는 축소된 임베딩 차원을 사용하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~1.6GB) 및 로딩에 몇 분이 걸릴 수 있습니다.
