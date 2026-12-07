# CLIP 텍스트 임베딩 예제

이 예제는 OpenAI의 CLIP(Contrastive Language-Image Pre-training) 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. CLIP은 텍스트 인코더와 이미지 인코더가 동일한 임베딩 공간을 공유하므로, 이 예제에서 생성한 텍스트 임베딩을 CLIP 이미지 임베딩과 직접 비교해 크로스모달 검색에 활용할 수 있습니다.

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
     -d '{"input": {"text": "a photo of a cat"}}'
   ```

   **웹 UI 사용:**
   - 웹 UI 열기: http://localhost:8081
   - 입력 매개변수 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"text": "a photo of a cat"}'
   ```

## 컴포넌트 세부사항

- **계열**: CLIP (OpenAI)
- **저장소**: [openai/clip-vit-base-patch32](https://huggingface.co/openai/clip-vit-base-patch32)
- **출력 차원**: 512
- **최대 시퀀스 길이**: 77 토큰
- **언어**: 영어 (주로)
- **라이선스**: MIT

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 512개 부동소수점 숫자 배열 |

## 활용 팁

CLIP의 텍스트 타워는 짧은 이미지 캡션으로 학습되었기 때문에 77 토큰 제한이 엄격하며, 긴 입력에서는 품질이 떨어집니다. `a photo of ...`, `a diagram of ...` 같이 짧고 서술적인 캡션을 사용하면 CLIP 이미지 임베딩과의 크로스모달 유사도에서 가장 좋은 결과를 얻을 수 있습니다.

## 문제 해결

- **입력이 예상과 다르게 잘림**: 입력은 77 토큰으로 제한되므로 긴 텍스트는 분할하거나 축약하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~600MB) 및 로딩에 1분 정도 걸릴 수 있습니다.
- **긴 문서에서 품질이 낮음**: CLIP은 장문 텍스트 검색용이 아닙니다. BGE나 E5 같은 텍스트 전용 임베딩 모델을 고려하세요.
